from __future__ import annotations

QUESTION_FLOW = [
    {
        "id": "incident_type",
        "label": "Tipo de siniestro",
        "prompt": "¿Qué tipo de siniestro ocurrió? (por ejemplo: inundación, incendio, rotura de cañería)",
        "input_type": "text",
    },
    {
        "id": "incident_date",
        "label": "Fecha del siniestro",
        "prompt": "¿Cuándo ocurrió el siniestro?",
        "input_type": "date",
    },
    {
        "id": "location",
        "label": "Lugar del siniestro",
        "prompt": "¿Dónde ocurrió? Indica dirección o ubicación lo más precisa posible.",
        "input_type": "text",
    },
    {
        "id": "description",
        "label": "Descripción del hecho",
        "prompt": "Cuéntanos con tus palabras qué pasó.",
        "input_type": "textarea",
    },
    {
        "id": "damaged_items",
        "label": "Bienes dañados",
        "prompt": "¿Qué bienes o partes de la propiedad resultaron dañados?",
        "input_type": "textarea",
    },
    {
        "id": "estimated_impact",
        "label": "Impacto estimado",
        "prompt": "Si puedes estimarlo, ¿cuál es el impacto o costo aproximado del daño?",
        "input_type": "text",
    },
    {
        "id": "contact_name",
        "label": "Nombre de contacto",
        "prompt": "Confirma tu nombre completo para que el agente pueda contactarte.",
        "input_type": "text",
    },
    {
        "id": "contact_phone",
        "label": "Teléfono de contacto",
        "prompt": "Confirma tu teléfono de contacto.",
        "input_type": "tel",
    },
]

QUESTION_BY_ID = {q["id"]: {**q, "position": i} for i, q in enumerate(QUESTION_FLOW)}


def narrative_from_answers(answers) -> str:
    by_id = {a.question_id: a.answer for a in answers}
    parts = [
        f"Tipo de siniestro: {by_id.get('incident_type', '')}",
        f"Fecha: {by_id.get('incident_date', '')}",
        f"Lugar: {by_id.get('location', '')}",
        f"Descripción: {by_id.get('description', '')}",
        f"Daños: {by_id.get('damaged_items', '')}",
        f"Impacto estimado: {by_id.get('estimated_impact', '')}",
    ]
    return "\n".join(parts).strip()
