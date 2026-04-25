from flask import Flask, jsonify, request
from flask_cors import CORS

from config import FLASK_HOST, FLASK_PORT, FLASK_DEBUG
from db.connection import init_db
from db.queries import (
    get_all_sources, insert_source, get_source_by_id, get_all_rfp_listings,
    get_rfp_listing_by_id, insert_rfp_listing, insert_crawl_run, get_crawl_runs,
    insert_task, get_tasks, insert_skill, get_skills,
    insert_certification, get_certifications,
    insert_eligibility_assessment, get_eligibility_assessment,
    insert_risk, get_risks, insert_hil_review, get_hil_reviews,
    insert_audit_log, get_audit_logs, insert_rfp_document, get_rfp_documents
)
from pipeline.pipeline import run_pipeline

# ─── App Setup ────────────────────────────────────────────────────────────────
app = Flask(__name__)
CORS(app)  # allow cross-origin requests from the React frontend


# ─── Startup: initialise tables ───────────────────────────────────────────────
with app.app_context():
    init_db()


# ─── Routes ───────────────────────────────────────────────────────────────────

@app.route("/")
def home():
    return {"message": "RFP Backend Running 🚀"}

@app.route("/health", methods=["GET"])
def health():
    """Simple liveness probe."""
    return jsonify({"status": "ok"}), 200


@app.route("/run-pipeline", methods=["POST"])
def api_run_pipeline():
    """
    Triggers the full RFP processing pipeline.

    Optional JSON body:
        { 
            "sources": [
                {"source_name": "...", "url": "...", "category": "...", "crawl_frequency": "..."},
                ...
            ]
        } – if supplied, seeds the source_urls table before running the pipeline.

    Returns 200 with the pipeline result dict, or 500 on unexpected error.
    """
    # Optionally seed new sources from the request body
    body = request.get_json(silent=True) or {}
    new_sources = body.get("sources", [])
    for source in new_sources:
        insert_source(
            source_name=source.get("source_name", ""),
            url=source.get("url", ""),
            category=source.get("category"),
            crawl_frequency=source.get("crawl_frequency")
        )

    try:
        result = run_pipeline()
        status_code = 200 if result["status"] == "success" else 500
        return jsonify(result), status_code
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route("/rfps", methods=["GET"])
def api_get_rfps():
    """
    Returns all stored RFP listings as a JSON array.
    Results are ordered newest-first (by detected_at).
    """
    rfps = get_all_rfp_listings()
    return jsonify(rfps), 200


# ─── Sources ───────────────────────────────────────────────────────────────────

@app.route("/sources", methods=["GET"])
def api_get_sources():
    """Returns all source URLs."""
    sources = get_all_sources()
    return jsonify(sources), 200


@app.route("/sources", methods=["POST"])
def api_create_source():
    """Creates a new source."""
    data = request.get_json(silent=True) or {}
    source_id = insert_source(
        source_name=data.get("source_name", ""),
        url=data.get("url", ""),
        category=data.get("category"),
        crawl_frequency=data.get("crawl_frequency")
    )
    if source_id:
        return jsonify({"source_id": source_id, "status": "created"}), 201
    return jsonify({"status": "error", "message": "Failed to create source"}), 500


# ─── RFP Details ────────────────────────────────────────────────────────────────

@app.route("/rfps/<int:rfp_id>/tasks", methods=["GET"])
def api_get_rfp_tasks(rfp_id):
    """Returns all tasks for an RFP."""
    tasks = get_tasks(rfp_id)
    return jsonify(tasks), 200


@app.route("/rfps/<int:rfp_id>/certifications", methods=["GET"])
def api_get_rfp_certifications(rfp_id):
    """Returns all certifications required for an RFP."""
    certifications = get_certifications(rfp_id)
    return jsonify(certifications), 200


@app.route("/rfps/<int:rfp_id>/documents", methods=["GET"])
def api_get_rfp_documents(rfp_id):
    """Returns all documents for an RFP."""
    documents = get_rfp_documents(rfp_id)
    return jsonify(documents), 200


@app.route("/rfps/<int:rfp_id>/eligibility", methods=["GET"])
def api_get_rfp_eligibility(rfp_id):
    """Returns eligibility assessment for an RFP."""
    assessment = get_eligibility_assessment(rfp_id)
    return jsonify(assessment or {}), 200


@app.route("/rfps/<int:rfp_id>/risks", methods=["GET"])
def api_get_rfp_risks(rfp_id):
    """Returns all risks for an RFP."""
    risks = get_risks(rfp_id)
    return jsonify(risks), 200


@app.route("/rfps/<int:rfp_id>/reviews", methods=["GET"])
def api_get_rfp_reviews(rfp_id):
    """Returns all HIL reviews for an RFP."""
    reviews = get_hil_reviews(rfp_id)
    return jsonify(reviews), 200


@app.route("/rfps/<int:rfp_id>/audit-logs", methods=["GET"])
def api_get_rfp_audit_logs(rfp_id):
    """Returns audit logs for an RFP."""
    logs = get_audit_logs(rfp_id)
    return jsonify(logs), 200


# ─── Entry Point ──────────────────────────────────────────────────────────────
if __name__ == "__main__":
    app.run(host=FLASK_HOST, port=FLASK_PORT, debug=FLASK_DEBUG)
