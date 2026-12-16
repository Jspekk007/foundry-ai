from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from foundry_ai.http.errors import register_exception_handlers


def test_http_handler_preserves_external_approval_request() -> None:
    app = FastAPI()
    register_exception_handlers(app)

    @app.post("/approval")
    async def approval_required() -> None:
        raise HTTPException(
            status_code=409,
            detail={
                "code": "external_approval_required",
                "message": "Approve remote processing to continue.",
            },
        )

    response = TestClient(app).post("/approval")

    assert response.status_code == 409
    assert response.json()["code"] == "external_approval_required"
    assert response.json()["detail"] == "Approve remote processing to continue."
    assert response.json()["type"].endswith("external-approval-required")


def test_http_handler_keeps_unrecognized_error_details_generic() -> None:
    app = FastAPI()
    register_exception_handlers(app)

    @app.post("/conflict")
    async def conflict() -> None:
        raise HTTPException(
            status_code=409,
            detail={"code": "private_failure", "message": "Private error detail."},
        )

    response = TestClient(app).post("/conflict")

    assert response.status_code == 409
    assert response.json()["detail"] == "The request could not be processed."
    assert "Private error detail." not in response.text
