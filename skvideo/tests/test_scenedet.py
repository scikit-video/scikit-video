import warnings
warnings.filterwarnings('ignore', category=UserWarning)

import numpy as np
import pytest
import skvideo.io
import skvideo.datasets
import skvideo.measure


#TODO: Check blas implementation, then check numerical accuracy.
#      The required inverse operation in ST-RRED differs across
#      blas implementations

def test_scenedet():
    vidpath = skvideo.datasets.bikes()

    vid = skvideo.io.vread(vidpath)

    boundaries = skvideo.measure.scenedet(vid)

    correct_boundaries = [0, 30, 76, 137, 187, 242]

    assert len(correct_boundaries) == len(boundaries), "Scene detection failed."

    error = np.sum(np.abs(correct_boundaries - boundaries))
    
    assert error < 1e-9, "Wrong boundaries detected"


def _progress_video():
    # Synthetic frames with edges in every frame, and a change of pattern.
    frames = np.zeros((5, 24, 24, 3), dtype=np.uint8)
    frames[:3, 5:18, 5:18] = 220
    frames[3:, 3:10, 3:21] = 180
    frames[3:, 14:21, 3:21] = 180
    return frames


@pytest.mark.parametrize("method, threshold", [
    ("histogram", 0.0001), ("edges", 0.01), ("intensity", 1.0),
])
def test_scenedet_progress(method, threshold, capsys):
    video = _progress_video()
    options = dict(method=method, parameter1=threshold, min_scene_length=0)
    expected = skvideo.measure.scenedet(video, **options)
    np.testing.assert_array_equal(expected, [0, 3])
    calls = []

    def report(completed, total):
        calls.append((completed, total))

    actual = skvideo.measure.scenedet(video, progress=report, **options)

    np.testing.assert_array_equal(actual, expected)
    assert calls == [(1, 4), (2, 4), (3, 4), (4, 4)]
    captured = capsys.readouterr()
    assert captured.out == captured.err == ""


@pytest.mark.parametrize("method", ["histogram", "edges", "intensity"])
def test_scenedet_progress_single_frame(method):
    calls = []
    actual = skvideo.measure.scenedet(
        _progress_video()[:1], method=method,
        progress=lambda completed, total: calls.append((completed, total)),
    )
    np.testing.assert_array_equal(actual, [0])
    assert calls == []
