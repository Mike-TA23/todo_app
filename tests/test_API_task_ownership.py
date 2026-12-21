import pytest
from sqlalchemy import select

from app.models import TaskModel


def test_each_user_sees_only_their_own_tasks(
    client, task_owner, other_user, task_payload
):
    alice_task = client.post(
        "/tasks/",
        headers=task_owner.headers,
        json=task_payload,
    )

    bob_task = client.post(
        "/tasks/",
        headers=other_user.headers,
        json={**task_payload, "title": "Bob's task"},
    )

    assert alice_task.status_code == 201
    assert bob_task.status_code == 201

    for user, expected in [
        (task_owner, alice_task),
        (other_user, bob_task),
    ]:
        response = client.get("/tasks/", headers=user.headers)

        assert response.status_code == 200
        assert response.json() == [expected.json()]


def test_ownership_applies_before_pagination(
    client, task_owner, other_user, task_factory
):
    task_factory(owner_id=other_user.id)
    task_factory(status="completed")
    task_factory(title="First match")
    task_factory(owner_id=other_user.id)
    second = task_factory(title="Second match")
    task_factory(title="Third match")

    response = client.get(
        "/tasks/",
        headers=task_owner.headers,
        params={
            "status": "pending",
            "offset": 1,
            "limit": 1,
        },
    )

    assert response.status_code == 200
    assert [task["id"] for task in response.json()] == [second.id]


@pytest.mark.parametrize("method", ["GET", "PUT", "PATCH", "DELETE"])
def test_other_user_cannot_access_or_change_task(
    client,
    task_owner,
    other_user,
    task_factory,
    task_payload,
    method,
):
    task = task_factory(title="Original title")
    path = f"/tasks/{task.id}"

    original = client.get(path, headers=task_owner.headers)

    assert original.status_code == 200

    body = task_payload if method in ("PUT", "PATCH") else None

    response = client.request(
        method,
        path,
        headers=other_user.headers,
        json=body,
    )

    assert response.status_code == 404

    after = client.get(path, headers=task_owner.headers)

    assert after.status_code == 200
    assert after.json() == original.json()


@pytest.mark.parametrize("method", ["POST", "PUT", "PATCH"])
def test_owner_id_in_request_body_cannot_assign_task_to_another_user(
    client,
    db_session,
    task_owner,
    other_user,
    task_factory,
    task_payload,
    method,
):
    payload = {
        **task_payload,
        "owner_id": other_user.id,
    }

    if method == "POST":
        response = client.post(
            "/tasks/",
            headers=task_owner.headers,
            json=payload,
        )

        assert response.status_code == 201
        task_id = response.json()["id"]

    else:
        task_id = task_factory().id

        response = client.request(
            method,
            f"/tasks/{task_id}",
            headers=task_owner.headers,
            json=payload,
        )

        assert response.status_code == 200

    stored_owner = db_session.scalar(
        select(TaskModel.owner_id).where(TaskModel.id == task_id)
    )

    assert stored_owner == task_owner.id


@pytest.mark.parametrize(
    "method, path",
    [
        ("GET", "/tasks/"),
        ("POST", "/tasks/"),
        ("GET", "/tasks/{id}"),
        ("PUT", "/tasks/{id}"),
        ("PATCH", "/tasks/{id}"),
        ("DELETE", "/tasks/{id}"),
    ],
)
def test_task_routes_require_authentication(
    client, task_factory, task_payload, method, path
):
    task = task_factory()

    body = task_payload if method in ("POST", "PUT", "PATCH") else None

    response = client.request(
        method,
        path.format(id=task.id),
        json=body,
    )

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"