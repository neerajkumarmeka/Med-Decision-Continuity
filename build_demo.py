from contextlib import closing
from pathlib import Path
from shutil import copyfile

from app import app
from stay import PROJECT_DIR, decision_documents, decisions_for_stay, open_case_database


def build_demo(output):
    """Render the same Flask pages as linked files on a static host."""
    output.mkdir(parents=True, exist_ok=True)
    (output / "static").mkdir(exist_ok=True)
    for asset in ("interface.css", "pharmacy.js"):
        copyfile(PROJECT_DIR / "static" / asset, output / "static" / asset)
    preview = "case-review-cream-plum.png"
    copyfile(PROJECT_DIR / "docs" / preview, output / "static" / preview)

    app.config["STATIC_DEMO"] = True
    try:
        client = app.test_client()

        def save(filename, path):
            response = client.get(path)
            if response.status_code != 200:
                raise RuntimeError(f"Expected 200 for {path}, received {response.status_code}")
            (output / filename).write_bytes(response.data)

        save("index.html", "/")
        save("cases.html", "/cases")
        save("pharmacy-review.html", "/pharmacy-review")
        with closing(open_case_database()) as db:
            for row in db.execute("SELECT case_id FROM hospital_stay ORDER BY case_id"):
                case_id = row["case_id"]
                path = f"/cases/{case_id}"
                save(f"{case_id}.html", path)
                save(f"{case_id}-r4.json", f"{path}/fhir")
                for decision in decisions_for_stay(db, case_id):
                    decision_id = decision["decision_id"]
                    fields, _, _, _ = decision_documents(db, decision)
                    for field in fields:
                        save(
                            f"{case_id}-{decision_id}-{field}.html",
                            f"{path}?decision={decision_id}&source={field}",
                        )
    finally:
        app.config.pop("STATIC_DEMO", None)


if __name__ == "__main__":
    destination = Path("demo-site")
    build_demo(destination)
    print(f"Browser demo: {destination.resolve() / 'index.html'}")
