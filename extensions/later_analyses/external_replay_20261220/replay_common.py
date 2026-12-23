"""Shared layer of the external_replay driver (protocol version: see driver_manifest.json).

The driver never edits frozen scoring/selection code. It loads a frozen
measurement_repair cell exactly as the parent runner does, replaces only the
corn-silage column of the hidden-DM moments handed to the parent's
``select_all`` and, when asked, only the corn-silage DM (and Ca, P) of the
evaluation states. Everything else is the parent's code path.
"""
import hashlib
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np

sys.dont_write_bytecode = True
HOME = Path(__file__).absolute().parent
WORK = HOME.parent
ROUND3 = WORK / "revision_round3_20261002"
MR = ROUND3 / "measurement_repair"
for p in (MR, ROUND3 / "information"):
    sys.path.insert(0, str(p))

import run_measurement as rm  # noqa: E402  (also puts the parent's helper paths on sys.path)
import run_information as ri  # noqa: E402
from posterior import BoundedGaussianPosterior  # noqa: E402
from model import observe  # noqa: E402
from scorer import noisy_fraction_observation  # noqa: E402
from run_ablation import reference_arrays  # noqa: E402

REPO = Path("/path/to/ration_reliability_study")
PARENT_PROTOCOL = MR / "protocol_private.json"
PARENT_PROTOCOL_SHA256 = "92a47d96586ca8f4c08d45a2b36150229f5ea96806459d9788f801afab8cfd19"
PARENT_FORMAL = ROUND3 / "measurement_formal"
CORN = "corn_silage_typical"
POLICIES = rm.POLICIES
PRIMARY = ("Q2_postUA_0p1", "Q2_postUA_0p5")
MULTIPLIERS = (0.1, 0.5)
CELLS = tuple(
    f"{case}__SD-H0__C0__trainr{r}" for case in ("dev_case_v3a", "dev_case_v3c") for r in (0, 1, 2)
)
MANIFEST = HOME / "driver_manifest.json"
DRIVER_FILES = tuple(json.loads(MANIFEST.read_text())["driver_files"])


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def driver_hashes():
    return {name: sha(HOME / name) for name in DRIVER_FILES if (HOME / name).exists()}


def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False, default=_default) + "\n")


def _default(v):
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (np.floating,)):
        return float(v)
    if isinstance(v, np.ndarray):
        return v.tolist()
    raise TypeError(type(v))


def load_cell(identity):
    """Load one frozen parent cell exactly as run_measurement.main does, without writing anything."""
    if sha(PARENT_PROTOCOL) != PARENT_PROTOCOL_SHA256:
        raise ValueError("parent protocol file differs from the registered sha256")
    cfg = ri.read(PARENT_PROTOCOL)
    cell = cfg["cells"][identity]
    if rm.code_hashes() != cfg["code_sha256"]:
        raise ValueError("parent measurement code differs from its frozen code_sha256")
    import common
    common.configure_repo(REPO)
    from ration_reliability.uncertainty.base import DrawSet
    from ration_reliability.uncertainty import RandomStreams
    from ration_reliability.nutrition.energy import EnergyColumnModel, ENERGY_COLUMN_ID
    from ration_reliability.evaluation.reference import evaluate_reference
    from source_model import build_source_scenario
    if common.source_manifest(REPO) != cfg["source_manifest"]:
        raise ValueError("original study source/config changed")
    ri.check_inputs(REPO, cfg)
    binding = cfg["parent_bindings"][cell["parent_key"]]
    fr, train, _ = rm.decode_parent(Path(binding["path"]), binding, DrawSet)
    ctx = common.load_context(cell["case"], ("SD-H0",))
    spec = ctx["ref"]
    if fr["reference_spec_fingerprint"] != spec.fingerprint() or fr["event"] != rm.EVENT:
        raise ValueError("original reference/needs changed")
    fm = build_source_scenario(ctx["worlds"]["SD-H0"]["fm"], "C0")
    world = EnergyColumnModel(fm, ctx["lin"])
    post = BoundedGaussianPosterior(observe(train))
    ingredients = tuple(train.ingredient_ids)
    nutrients = tuple(train.nutrient_ids)
    corn = ingredients.index(CORN)
    dm_mean = np.asarray(fr["dm_mean"], float)
    dm_sd = np.asarray(fr["dm_sd_sample_ddof1"], float)
    if dm_mean.shape != (len(ingredients),):
        raise ValueError("frozen DM moments axis differs from training ingredients")
    formal_dir = PARENT_FORMAL / cell["case"] / "SD-H0" / "C0" / f"trainroot{cell['training_root_index']}"
    return SimpleNamespace(
        identity=identity, cfg=cfg, cell=cell, fr=fr, spec=spec, world=world, post=post,
        DrawSet=DrawSet, RandomStreams=RandomStreams, evaluate_reference=evaluate_reference,
        energy_id=ENERGY_COLUMN_ID, ingredients=ingredients, nutrients=nutrients, corn=corn,
        dm_mean=dm_mean, dm_sd=dm_sd, q=np.asarray(fr["q"]), costs=np.asarray(fr["costs"]),
        formal_dir=formal_dir, model_fingerprint=fm.fingerprint(),
    )


def moments(c, corn_mean=None, corn_sd=None):
    """Frozen hidden-DM moments with only the corn-silage column optionally replaced."""
    m, s = c.dm_mean.copy(), c.dm_sd.copy()
    if corn_mean is not None:
        m[c.corn] = float(corn_mean)
    if corn_sd is not None:
        s[c.corn] = float(corn_sd)
    return m, s


def noisy_observations(c, truth, z):
    return {k: noisy_fraction_observation(truth.theta, z, c.post.sd, k)[0] for k in MULTIPLIERS}


def select(c, truth, noisy, dm_mean, dm_sd):
    """Parent select_all on a copy of the frozen policy dict whose DM moments are replaced."""
    fr = dict(c.fr)
    fr["dm_mean"] = [float(v) for v in dm_mean]
    fr["dm_sd_sample_ddof1"] = [float(v) for v in dm_sd]
    return rm.select_all(truth, noisy, c.post, fr, c.spec, c.cfg["score_chunk"])


def with_replacement(c, base, tag, corn_dm=None, corn_ca=None, corn_p=None):
    """Copy of ``base`` with corn-silage DM (fraction as fed) and/or Ca, P (fraction of DM) replaced.

    Scalars or arrays broadcastable to the number of states. The energy column does not
    depend on Ca or P, which is asserted.
    """
    theta = np.array(base.theta, dtype=float)
    d = np.array(base.d, dtype=float)
    if corn_dm is not None:
        val = np.broadcast_to(np.asarray(corn_dm, float), (base.n_draws,))
        if np.any(~np.isfinite(val)) or np.any(val <= 0) or np.any(val > 1):
            raise ValueError("corn DM must be a fraction in (0, 1]")
        d[:, c.corn] = val
    for name, val in (("Ca", corn_ca), ("P", corn_p)):
        if val is not None:
            v = np.broadcast_to(np.asarray(val, float), (base.n_draws,))
            if np.any(~np.isfinite(v)) or np.any(v < 0) or np.any(v > 1):
                raise ValueError(f"corn {name} must be a fraction in [0, 1]")
            theta[:, c.corn, base.nutrient_ids.index(name)] = v
    e = base.nutrient_ids.index(c.energy_id)
    if not np.array_equal(theta[:, :, e], np.asarray(base.theta)[:, :, e]):
        raise AssertionError("energy column changed by replacement")
    return c.DrawSet(theta, d, base.stream, f"{base.stream_id}|{tag}", base.model_id,
                     base.model_fingerprint, base.ingredient_ids, base.nutrient_ids, base.is_synthetic)


def evaluate(c, test, assignment):
    return reference_arrays(c.q, assignment, test, c.spec, c.evaluate_reference)


def parent_saved_test(c):
    """Parent formal test states and noise normals; sha256 checked against the parent's own records."""
    test, meta = ri.saved_draw(c.formal_dir, "test_states", c.DrawSet)
    z_path = c.formal_dir / "restricted" / "independent_nutrient_noise_normals.npz"
    with np.load(z_path, allow_pickle=False) as a:
        z = np.array(a["nutrient"])
    return test, z, dict(test_states_sha256=meta["sha256"], test_fingerprint=test.fingerprint,
                         noise_normals_sha256=sha(z_path))
