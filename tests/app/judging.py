"""A test's reviewer for the worked cases (docs/progress/M50): answers what the check answers, so approval can go on."""


def judge(c, pid, clause, reviewer="t"):
    got = c.get(f"/api/projects/{pid}/cases", params={"clause": clause}).json()
    if not got.get("available"):
        return got
    send = lambda answers: c.post(f"/api/projects/{pid}/cases",  # noqa: E731
                                  json={"clause": clause, "answers": answers, "reviewer": reviewer})
    first = send({case["id"]: "unsure" for case in got["cases"]}).json()
    return send({r["id"]: r["check"] for r in first["results"]}).json()


def approve(c, pid, clause, reviewer="t"):
    """Approve as a reviewer who reads the note about a missing condition (docs/progress/M53) and no other note: notes of the
    second reader still block, as they did. Returns the conditions noted and the server's answer."""
    read = c.post(f"/api/projects/{pid}/review", json={"clause": clause}).json()
    critic = read.get("review", {}).get("review", {})
    noted = read.get("conditions", [])
    return noted, c.post(f"/api/projects/{pid}/decision", json={
        "clause": clause, "action": "approve", "reviewer": reviewer,
        "acknowledge": bool(noted) and not (critic.get("issues") or critic.get("limitations"))})
