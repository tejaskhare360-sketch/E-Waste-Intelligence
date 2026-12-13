from datetime import datetime

BIN_MAPPING = {
    "Battery": "Bin 1",
    "Cable": "Bin 2",
    "Keyboard": "Bin 3",
    "Laptop": "Bin 4",
    "Mobile": "Bin 5",
    "Mouse": "Bin 6",
    "PCB": "Bin 7"
}


def sort_item(category):
    if category not in BIN_MAPPING:
        return {
            "success": False,
            "message": "Unknown e-waste category"
        }

    return {
        "success": True,
        "category": category,
        "destination": BIN_MAPPING[category],
        "mechanism": "SIMULATED",
        "sorted_at": datetime.now().isoformat()
    }


if __name__ == "__main__":
    print(sort_item("PCB"))