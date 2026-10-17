"""Web panel: view and change both networks from a phone, no terminal needed.

    python3 -m extender.web   # serves on port 5000

Saving only updates the settings file. The boot job applies it on the next restart.
"""

from flask import Flask, abort, redirect, render_template, request, url_for

from . import config

app = Flask(__name__)

NETWORKS = {
    "uplink": "Upstream Wi-Fi (the network the extender joins)",
    "hotspot": "Hotspot (the network the extender broadcasts)",
}


@app.route("/")
def index():
    settings = config.load()
    return render_template(
        "index.html",
        networks=NETWORKS,
        settings=settings,
        saved=request.args.get("saved") == "1",
    )


@app.route("/edit/<which>", methods=["GET", "POST"])
def edit(which):
    if which not in NETWORKS:
        abort(404)
    settings = config.load()
    network = getattr(settings, which)
    problems = []
    if request.method == "POST":
        network = config.Network(request.form.get("ssid", ""), request.form.get("password", ""))
        problems = config.check(network)
        if not problems:
            if which == "uplink":
                config.save(config.Settings(network, settings.hotspot))
            else:
                config.save(config.Settings(settings.uplink, network))
            return redirect(url_for("index", saved=1))
    return render_template(
        "edit.html",
        which=which,
        title=NETWORKS[which],
        network=network,
        problems=problems,
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
