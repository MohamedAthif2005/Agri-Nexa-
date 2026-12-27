from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

import tensorflow as tf


IMAGE_SIZE = (224, 224)
AUTOTUNE = tf.data.AUTOTUNE
DEFAULT_DATA_DIR = Path(__file__).resolve().parents[1] / "data" / "plantvillage"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Train a MobileNetV2 PlantVillage classifier using transfer learning."
    )
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=DEFAULT_DATA_DIR,
        help=(
            "Directory containing one subdirectory per PlantVillage class "
            f"(default: {DEFAULT_DATA_DIR})."
        ),
    )
    parser.add_argument("--output-dir", type=Path, default=Path("models"),
                        help="Directory in which to save the trained model and labels.")
    parser.add_argument(
        "--quick",
        action="store_true",
        help="Smoke-test training: use 3 images per class, 1 head-only epoch, and save under models/quick.",
    )
    parser.add_argument(
        "--max-images-per-class",
        type=int,
        default=None,
        help="Optional deterministic per-class cap; leaves the dataset files untouched.",
    )
    parser.add_argument("--epochs", type=int, default=8, help="Frozen-backbone training epochs.")
    parser.add_argument("--fine-tune-epochs", type=int, default=8,
                        help="Fine-tuning epochs for the final MobileNetV2 layers.")
    parser.add_argument("--batch-size", type=int, default=32)
    return parser.parse_args()


def build_model(class_count: int) -> tuple[tf.keras.Model, tf.keras.Model]:
    inputs = tf.keras.Input(shape=(*IMAGE_SIZE, 3), name="leaf_image")
    augment = tf.keras.Sequential(
        [
            tf.keras.layers.RandomFlip("horizontal"),
            tf.keras.layers.RandomRotation(0.08),
            tf.keras.layers.RandomZoom(0.1),
        ],
        name="training_augmentation",
    )
    x = augment(inputs)
    x = tf.keras.layers.Rescaling(1.0 / 127.5, offset=-1, name="mobilenet_normalization")(x)
    backbone = tf.keras.applications.MobileNetV2(
        input_shape=(*IMAGE_SIZE, 3), include_top=False, weights="imagenet"
    )
    backbone.trainable = False
    x = backbone(x, training=False)
    x = tf.keras.layers.GlobalAveragePooling2D()(x)
    x = tf.keras.layers.Dropout(0.25)(x)
    outputs = tf.keras.layers.Dense(class_count, activation="softmax", name="disease_probabilities")(x)
    model = tf.keras.Model(inputs, outputs, name="plantvillage_mobilenetv2")
    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=1e-3),
        loss="categorical_crossentropy",
        metrics=["accuracy"],
    )
    return model, backbone


def load_datasets(
    data_dir: Path,
    batch_size: int,
    validation_fraction: float = 0.2,
    max_images_per_class: int | None = None,
) -> tuple[tf.data.Dataset, tf.data.Dataset, list[str]]:
    if max_images_per_class is not None and max_images_per_class < 2:
        raise SystemExit("--max-images-per-class must be at least 2 (one train and one validation image).")
    class_dirs = sorted(path for path in data_dir.iterdir() if path.is_dir())
    if len(class_dirs) < 2:
        raise SystemExit("At least two class directories are required to train a classifier.")

    rng = random.Random(42)
    train_paths: list[str] = []
    train_labels: list[int] = []
    validation_paths: list[str] = []
    validation_labels: list[int] = []
    supported_extensions = {".jpg", ".jpeg", ".png", ".webp"}
    class_names = [path.name for path in class_dirs]

    for label, class_dir in enumerate(class_dirs):
        image_paths = sorted(
            path for path in class_dir.iterdir()
            if path.is_file() and path.suffix.lower() in supported_extensions
        )
        if len(image_paths) < 2:
            raise SystemExit(f"Class '{class_dir.name}' must contain at least two supported images.")
        rng.shuffle(image_paths)
        if max_images_per_class is not None:
            image_paths = image_paths[:max_images_per_class]
        validation_count = min(len(image_paths) - 1, max(1, round(len(image_paths) * validation_fraction)))
        validation_paths.extend(str(path) for path in image_paths[:validation_count])
        validation_labels.extend([label] * validation_count)
        train_paths.extend(str(path) for path in image_paths[validation_count:])
        train_labels.extend([label] * (len(image_paths) - validation_count))

    def decode_image(path: tf.Tensor, label: tf.Tensor) -> tuple[tf.Tensor, tf.Tensor]:
        image = tf.io.decode_image(
            tf.io.read_file(path), channels=3, expand_animations=False
        )
        image.set_shape((None, None, 3))
        image = tf.image.resize(image, IMAGE_SIZE)
        return image, tf.one_hot(label, depth=len(class_names))

    train_data = (
        tf.data.Dataset.from_tensor_slices((train_paths, train_labels))
        .shuffle(len(train_paths), seed=42, reshuffle_each_iteration=True)
        .map(decode_image, num_parallel_calls=AUTOTUNE)
        .batch(batch_size)
        .prefetch(AUTOTUNE)
    )
    validation_data = (
        tf.data.Dataset.from_tensor_slices((validation_paths, validation_labels))
        .map(decode_image, num_parallel_calls=AUTOTUNE)
        .batch(batch_size)
        .prefetch(AUTOTUNE)
    )
    return train_data, validation_data, class_names


def main() -> None:
    args = parse_args()
    output_dir = args.output_dir
    max_images_per_class = args.max_images_per_class
    epochs = args.epochs
    fine_tune_epochs = args.fine_tune_epochs
    if args.quick:
        max_images_per_class = 3
        epochs = 1
        fine_tune_epochs = 0
        if output_dir == Path("models"):
            output_dir = Path("models") / "quick"

    tf.keras.utils.set_random_seed(42)
    if not args.data_dir.is_dir():
        raise SystemExit(f"Dataset directory does not exist: {args.data_dir}")
    if epochs < 1 or fine_tune_epochs < 0 or args.batch_size < 1:
        raise SystemExit("Epoch counts and batch size must be positive (fine-tune epochs may be zero).")
    if max_images_per_class is not None and max_images_per_class < 2:
        raise SystemExit("--max-images-per-class must be at least 2.")

    train_data, validation_data, class_names = load_datasets(
        args.data_dir,
        args.batch_size,
        max_images_per_class=max_images_per_class,
    )
    if args.quick:
        print(
            f"Quick mode: at most {max_images_per_class} images/class, "
            f"1 head-only epoch, {len(class_names)} classes."
        )

    model, backbone = build_model(len(class_names))
    callbacks = [
        tf.keras.callbacks.EarlyStopping(
            monitor="val_accuracy", patience=3, mode="max", restore_best_weights=True
        )
    ]
    model.fit(
        train_data,
        validation_data=validation_data,
        epochs=epochs,
        callbacks=callbacks,
        shuffle=False,
    )

    if fine_tune_epochs:
        backbone.trainable = True
        for layer in backbone.layers[:-30]:
            layer.trainable = False
        for layer in backbone.layers:
            if isinstance(layer, tf.keras.layers.BatchNormalization):
                layer.trainable = False
        model.compile(
            optimizer=tf.keras.optimizers.Adam(learning_rate=1e-5),
            loss="categorical_crossentropy",
            metrics=["accuracy"],
        )
        model.fit(
            train_data,
            validation_data=validation_data,
            epochs=fine_tune_epochs,
            callbacks=callbacks,
            shuffle=False,
        )

    output_dir.mkdir(parents=True, exist_ok=True)
    model.save(output_dir / "plant_disease_mobilenetv2.keras")
    with (output_dir / "class_names.json").open("w", encoding="utf-8") as label_file:
        json.dump(class_names, label_file, ensure_ascii=False, indent=2)
    print(f"Saved trained model and {len(class_names)} class labels to {output_dir.resolve()}")


if __name__ == "__main__":
    main()
