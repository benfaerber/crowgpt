"""Crow Chat — ask CrowGPT for a call, get the clip back as a reply.

The dashboard's chat page posts a request here and polls the list; the actual
generation runs in `worker/generate_worker.py` under crowgpt's venv, because
torch work never sits in a Flask request and this process must never import it.

The buttons come from the server (`models` in the list response, each with the
call types it takes) so the page cannot offer a model or a type the queue would
refuse. A model with no call types answers a bare caw request — call_type NULL.

NO WIRE_VERSION BUMP. Operator surface, like training.py. The phone neither
knows nor cares.
"""

from flask import abort, jsonify, request, send_from_directory

from ..stores.contributors import FLEET_ROLES
from ..stores.generations import DEFAULT_MODEL, JOINT_MODEL, REGIONS, chat_models


def register(app, d) -> None:
    generations = d.generations
    current_actor = d.current_actor

    # Rebuilt from FLEET_ROLES rather than imported from another section, for
    # the reason training.py gives: Deps exists so a section cannot quietly
    # acquire a dependency, and borrowing another module's closure would be
    # exactly that.
    def current_operator() -> dict:
        _, contributor = current_actor()
        if contributor["role"] not in FLEET_ROLES:
            abort(403, "operator role required")
        return contributor

    def list_generations():
        current_operator()
        models = []
        for name, call_types in chat_models().items():
            item = {"name": name, "call_types": list(call_types)}
            if name == JOINT_MODEL:
                item["regions"] = list(REGIONS)
            models.append(item)
        return jsonify({
            "models": models,
            "generations": generations.recent(),
        })

    def create_generation():
        operator = current_operator()
        body = request.get_json(silent=True)
        if not isinstance(body, dict):
            abort(400, "expected a generation request")

        def optional_name(key):
            value = body.get(key)
            if value is not None and not isinstance(value, str):
                abort(400, f"{key} must be a string")
            return (value or "").strip() or None

        model = optional_name("model") or DEFAULT_MODEL
        if model not in chat_models():
            abort(400, f"model must be one of: {', '.join(chat_models())}")
        try:
            row = generations.request(optional_name("call_type"), model=model,
                                      region=optional_name("region"),
                                      contributor_id=operator["id"])
        except ValueError as exc:
            abort(400, str(exc))
        return jsonify(row), 201

    def forget_generations():
        current_operator()
        return jsonify({"forgotten": generations.forget()})

    def generation_audio(generation_id):
        current_operator()
        row = generations.get(generation_id)
        if row is None:
            abort(404, "no such generation")
        if row["state"] != "done":
            abort(409, f"generation is {row['state']}, not done")
        # send_from_directory rather than send_file, because it refuses path
        # traversal — the ref is server-minted, but the property should not
        # depend on that staying true.
        return send_from_directory(generations.clip_dir, row["storage_ref"],
                                   mimetype="audio/wav")

    app.add_url_rule("/api/generations", "list_generations", list_generations,
                     methods=["GET"])
    app.add_url_rule("/api/generations", "create_generation", create_generation,
                     methods=["POST"])
    app.add_url_rule("/api/generations", "forget_generations",
                     forget_generations, methods=["DELETE"])
    app.add_url_rule("/api/generations/<int:generation_id>/audio",
                     "generation_audio", generation_audio, methods=["GET"])
