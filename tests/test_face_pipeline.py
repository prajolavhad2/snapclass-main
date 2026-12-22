import importlib
import sys
from types import ModuleType
from unittest import TestCase
from unittest.mock import Mock, patch

import numpy as np
from PIL import Image, ImageOps


database_stub = ModuleType("src.database.db")
database_stub.get_all_students = Mock(return_value=[])
with patch.dict(sys.modules, {"src.database.db": database_stub}):
    face_pipeline = importlib.import_module("src.pipelines.face_pipeline")
    sys.modules.pop("src.pipelines.face_pipeline", None)
    pipeline_package = sys.modules.get("src.pipelines")
    if getattr(pipeline_package, "face_pipeline", None) is face_pipeline:
        delattr(pipeline_package, "face_pipeline")


class FaceEmbeddingTests(TestCase):
    def test_retries_detection_with_equalized_grayscale(self):
        class Detector:
            def __init__(self):
                self.images = []

            def __call__(self, image, _upsample):
                if _upsample != 1:
                    raise AssertionError("Expected one detector upsample")
                self.images.append(image.copy())
                return [] if image.ndim == 3 else [object()]

        detector = Detector()
        shape_predictor = Mock(return_value="face-shape")
        face_recognizer = Mock()
        face_recognizer.compute_face_descriptor.return_value = np.arange(128)
        image = np.arange(20 * 20 * 4, dtype=np.uint8).reshape((20, 20, 4))

        with patch.object(
            face_pipeline,
            "load_dlib_models",
            return_value=(detector, shape_predictor, face_recognizer),
        ):
            embeddings = face_pipeline.get_face_embeddings(image)

        rgb_image = np.asarray(Image.fromarray(image).convert("RGB"))
        expected_fallback = np.asarray(
            ImageOps.equalize(Image.fromarray(rgb_image).convert("L"))
        )
        self.assertEqual(len(embeddings), 1)
        np.testing.assert_array_equal(detector.images[0], rgb_image)
        np.testing.assert_array_equal(detector.images[1], expected_fallback)
        self.assertEqual(embeddings[0].shape, (128,))
        face_recognizer.compute_face_descriptor.assert_called_once()
        descriptor_args = face_recognizer.compute_face_descriptor.call_args.args
        np.testing.assert_array_equal(descriptor_args[0], rgb_image)
        self.assertEqual(descriptor_args[1:], ("face-shape", 1))
