import os
from datetime import datetime


def _safe_name_fragment(name: str) -> str:
    if not name:
        return "unknown"
    safe = "".join(c for c in name if c.isalnum() or c in (' ', '_', '-')).strip().replace(' ', '_')
    return safe[:40]


def generate_user_report(user_id, full_name, username, email, phone, role, car_model=None, car_number=None):
    """Generate a registration report for a user (driver or passenger).

    Returns absolute path to the generated report.
    """
    reports_dir = os.path.join("assets", "reports")
    os.makedirs(reports_dir, exist_ok=True)
    timestamp = datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
    safe_name = _safe_name_fragment(full_name)
    filename = f"{role}_{user_id}_{safe_name}_{timestamp}.txt"
    path = os.path.join(reports_dir, filename)

    lines = [
        f"{role.capitalize()} Registration Report\n",
        f"Generated: {datetime.utcnow().isoformat()} UTC\n",
        f"User ID: {user_id}\n",
        f"Full Name: {full_name}\n",
        f"Username: {username}\n",
        f"Role: {role}\n",
        f"Email: {email or 'N/A'}\n",
        f"Phone: {phone or 'N/A'}\n",
    ]

    # Include car details for drivers if present
    if car_model or car_number:
        lines.extend([
            f"Car Model: {car_model or 'N/A'}\n",
            f"Car Number: {car_number or 'N/A'}\n",
            "\n",
        ])

    # continue with notes
    lines.extend([
        "\n",
        "Notes:\n",
        "- This report was automatically generated after registration.\n",
        "- Verify identity/documents as needed.\n",
    ])

    with open(path, 'w', encoding='utf-8') as f:
        f.writelines(lines)

    return os.path.abspath(path)


# Backwards-compatible helper
def generate_driver_report(driver_id, full_name, username, email, phone, car_model=None, car_number=None):
    return generate_user_report(driver_id, full_name, username, email, phone, 'driver', car_model, car_number)
