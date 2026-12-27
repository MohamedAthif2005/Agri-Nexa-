from __future__ import annotations

from typing import TypedDict


class Guidance(TypedDict):
    information: str
    recommended_actions: list[str]


_GUIDANCE: dict[str, Guidance] = {
    "healthy": {
        "information": "The model found no disease pattern among its trained PlantVillage classes. Keep monitoring the crop; this result does not rule out pests, nutrient issues, or unfamiliar diseases.",
        "recommended_actions": [
            "Continue routine scouting, especially on new growth and the undersides of leaves.",
            "Maintain good airflow and water near the soil where practical.",
            "Do not apply a pesticide based on this result alone.",
        ],
    },
    "apple scab": {
        "information": "Apple scab is a fungal disease that can cause olive-to-dark lesions on leaves and fruit, especially in wet spring conditions.",
        "recommended_actions": [
            "Remove fallen infected leaves where practical to reduce overwintering inoculum.",
            "Improve canopy airflow and avoid prolonged leaf wetness.",
            "Ask a local extension specialist about locally approved management and timing.",
        ],
    },
    "early blight": {
        "information": "Early blight commonly causes brown leaf spots with concentric rings and can progress from older foliage upward.",
        "recommended_actions": [
            "Remove heavily affected leaves without working through wet plants.",
            "Use crop rotation and keep foliage dry where practical.",
            "Confirm the diagnosis locally before choosing any treatment.",
        ],
    },
    "late blight": {
        "information": "Late blight is a potentially fast-spreading disease of tomato and potato that can damage leaves, stems, and fruit in cool, wet weather.",
        "recommended_actions": [
            "Inspect nearby plants and contact local agricultural extension promptly if symptoms are spreading.",
            "Avoid moving potentially infected plant material between fields.",
            "Follow local official guidance for confirmation and management.",
        ],
    },
    "bacterial spot": {
        "information": "Bacterial spot can produce small dark lesions on leaves and fruit and is often favored by warm, wet conditions.",
        "recommended_actions": [
            "Avoid handling plants while wet and sanitize tools between affected plants.",
            "Use clean seed and transplants in future plantings where available.",
            "Seek local advice; symptoms can resemble other leaf-spot diseases.",
        ],
    },
    "powdery mildew": {
        "information": "Powdery mildew typically appears as pale, powder-like growth on leaf surfaces and can reduce plant vigor.",
        "recommended_actions": [
            "Improve spacing and airflow around plants.",
            "Remove severely affected leaves and dispose of them appropriately.",
            "Check crop-specific local guidance before using a treatment.",
        ],
    },
    "leaf mold": {
        "information": "Leaf mold is a fungal disease often associated with high humidity; pale areas above leaves may correspond to growth underneath.",
        "recommended_actions": [
            "Reduce humidity and increase ventilation in protected growing areas.",
            "Avoid overhead watering and remove severely affected foliage.",
            "Confirm the cause locally, since several diseases look similar.",
        ],
    },
    "septoria leaf spot": {
        "information": "Septoria leaf spot commonly causes numerous small, dark-edged spots, often first appearing on older leaves.",
        "recommended_actions": [
            "Remove infected lower leaves and plant debris when conditions are dry.",
            "Use mulch and avoid overhead irrigation to limit soil splash.",
            "Rotate susceptible crops and consult local extension guidance.",
        ],
    },
    "rust": {
        "information": "Rust diseases often produce orange, yellow, or brown pustules on leaves and vary by crop and pathogen.",
        "recommended_actions": [
            "Remove badly affected leaves when practical and improve airflow.",
            "Avoid moving infected plant material to other growing areas.",
            "Identify the crop-specific rust with local expertise before treatment.",
        ],
    },
}


def get_guidance(class_name: str) -> Guidance:
    """Return cautious, general guidance for a PlantVillage class label."""
    normalized = class_name.lower().replace("___", " ").replace("_", " ").strip()
    if "healthy" in normalized:
        return _GUIDANCE["healthy"]

    for key, guidance in _GUIDANCE.items():
        if key != "healthy" and key in normalized:
            return guidance

    return {
        "information": (
            f"The model's closest trained class is {normalized}. Plant symptoms can overlap, "
            "so this image-based result should be confirmed before taking action."
        ),
        "recommended_actions": [
            "Inspect nearby plants and compare symptoms on several leaves.",
            "Remove severely affected leaves if appropriate, and clean tools after use.",
            "Avoid overhead watering where practical and seek crop-specific local advice before treatment.",
        ],
    }
