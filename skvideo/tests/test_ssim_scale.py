"""Regression coverage for SSIM's optional spatial downsampling."""
import numpy as np
import pytest
from numpy.testing import assert_allclose

from skvideo.measure.ssim import ssim, ssim_full


@pytest.mark.parametrize(
    "height,width,factor",
    [(643, 646, 3), (768, 769, 3), (1025, 1025, 4), (768, 768, 3)],
)
@pytest.mark.parametrize("scale_fix", [True, False])
def test_ssim_scale_uses_sampled_frame_dimensions(height, width, factor, scale_fix):
    reference = np.full((height, width), 100, dtype=np.uint8)
    distorted = np.full((height, width), 110, dtype=np.uint8)

    # For two constant luminances, the contrast-structure term equals one.
    # This analytic reference is independent of the sampling implementation.
    c1 = (0.01 * 255) ** 2
    expected = (2 * 100 * 110 + c1) / (100**2 + 110**2 + c1)

    score = ssim(reference, distorted, scaleFix=scale_fix)
    scores, maps, contrasts, contrast_maps = ssim_full(
        reference, distorted, scaleFix=scale_fix
    )
    step = factor if scale_fix else 1
    expected_shape = (
        1, len(range(0, height, step)) - 10, len(range(0, width, step)) - 10
    )

    assert maps.shape == contrast_maps.shape == expected_shape
    assert_allclose(score, scores, rtol=0, atol=1e-7)
    assert_allclose(scores, expected, rtol=0, atol=5e-5)
    assert_allclose(contrasts, 1, rtol=0, atol=5e-5)
    assert_allclose(maps, expected, rtol=0, atol=5e-5)
    assert_allclose(contrast_maps, 1, rtol=0, atol=5e-5)


def test_msssim_handles_nondivisible_dimensions():
    from skvideo.measure import msssim

    image = np.full((643, 646), 120, dtype=np.uint8)
    assert_allclose(msssim(image, image), [1], rtol=0, atol=5e-5)


@pytest.mark.parametrize(
    "height,width,bitdepth,expected",
    [
        (643, 646, 8, 0.9932189485131216),
        (768, 769, 10, 0.9964399446022474),
        (1025, 1025, 8, 0.9973754166731359),
    ],
)
def test_scaled_ssim_matches_independent_reference(height, width, bitdepth, expected):
    # Reference: scikit-image 0.26.0 structural_similarity with gaussian_weights,
    # sigma=1.5, use_sample_covariance=False and data_range=2**bitdepth-1;
    # inputs were box-filtered with symmetric boundaries and decimated by
    # max(1, round(min(height, width)/256)), matching scaleFix preprocessing.
    # Pin the independently measured scores without adding a test dependency.
    y, x = np.indices((height, width))
    limit = (1 << bitdepth) - 1
    reference = ((13*x + 7*y + 19*((x//11 + y//13) % 2)) % (limit + 1)).astype(
        np.uint16
    )
    distorted = np.clip(
        reference.astype(np.int32) + ((x + 3*y) % 17 - 8)*3, 0, limit
    ).astype(np.uint16)

    assert_allclose(
        ssim(reference, distorted, bitdepth=bitdepth), [expected], rtol=0, atol=5e-5
    )
