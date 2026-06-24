import json

def get_recent_deployments(service_name: str):
    with open(
        "data/deployments/deployment_history.json",
        "r"
    ) as f:
        deployments = json.load(f)

    return [
        d
        for d in deployments
        if d["service"] == service_name
    ]