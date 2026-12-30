"""Host contract tests for M061-M080 (omega_layers_color.py)."""
import numpy as np
import pytest

import omega_layers_color as olc


def test_m061_m062_m063_panorama():
    adj = olc.build_panorama_graph(3, [(0, 1, 0.4), (1, 2, 0.35), (0, 2, 0.01)], min_overlap=0.1)
    assert olc.graph_connected(adj)
    adj_disc = olc.build_panorama_graph(3, [(0, 1, 0.4)], min_overlap=0.1)
    assert not olc.graph_connected(adj_disc)

    cost = np.full((10, 8), 5.0)
    cost[:, 3] = 0.1
    path = olc.min_error_seam_path(cost)
    assert path.shape == (10,) and np.all(path == 3)

    ys, xs = olc.cylindrical_warp_coords((32, 32), 500.0)
    assert ys.shape == (32, 32) and np.isfinite(ys).all() and np.isfinite(xs).all()


def test_m065_to_m069_layers():
    proj = olc.LayerProject("a" * 64)
    proj.add_layer("exposure", {"ev": 0.5}, label="science")
    proj.add_layer("contrast", {"amount": 0.1}, label="creative_derivative")
    assert len(proj.layers) == 2
    proj.undo()
    assert len(proj.layers) == 1
    proj.redo()
    assert len(proj.layers) == 2
    assert proj.to_dict()["source_sha256"] == "a" * 64

    m = olc.intersect_validity_mask([1.0, 0.5], [True, False])
    assert m.tolist() == [1.0, 0.0]
    base = np.full((4, 4, 3), 0.2)
    layer = np.full((4, 4, 3), 0.8)
    out = olc.composite_linear_layer(base, layer, np.full((4, 4), 0.5), mode="normal")
    assert np.allclose(out, 0.5)
    assert np.allclose(olc.apply_exposure_adjustment(base, 1.0), 0.4)


def test_m070_to_m075_color_and_tone():
    rgb = np.full((8, 8, 3), 100.0)
    assert np.allclose(olc.apply_color_matrix_3x3(rgb, np.eye(3)), rgb)
    assert np.allclose(olc.normalize_wb_gains([2.0, 1.0, 1.5]), [2.0, 1.0, 1.5])
    assert olc.normalize_wb_gains([4.0, 2.0, 3.0])[1] == pytest.approx(1.0)

    clipped = np.full((4, 4, 3), 1000.0)
    clipped[1, 1, 0] = 16383.0
    rec = olc.reconstruct_clipped_highlights_ratio(clipped, clip_level=16383.0)
    assert rec.shape == clipped.shape and np.isfinite(rec).all()

    xs = np.linspace(0.0, 10.0, 50)
    ys = olc.filmic_rolloff_monotonic(xs, shoulder=2.0)
    assert np.all(np.diff(ys) > 0.0)

    assert olc.chroma_moire_energy(rgb) == 0.0
    assert olc.float64_shadow_accumulation_error([1.0] * 1000) == pytest.approx(0.0)
