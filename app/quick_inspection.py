"""Generated sample inspection with a human decision and a lot record."""

from dataclasses import dataclass
from io import BytesIO

from fastapi import APIRouter, Form, HTTPException, Request
from fastapi.responses import Response
from PIL import ImageEnhance

from .db import session
from .visurex_app.demo.images import drawing
from .visurex_app.demo.reset import demo_day


@dataclass(frozen=True)
class Product:
    name: str
    code: str
    normal: str
    defect: str
    defect_name: str


PRODUCTS = {
    "washer": Product("Flat washer", "W-12", "washer-normal", "washer-scratch", "Surface scratch"),
    "bracket": Product("Mounting bracket", "B-40", "bracket-normal", "bracket-missing-hole", "Missing hole"),
    "bushing": Product("Bushing", "S-08", "bushing-normal", "bushing-chipped", "Chipped edge"),
}
ADVICE = {
    "normal": ("Looks normal", "Check the piece before recording your call."),
    "defect": ("Look here", "Compare the photo with the possible defect before recording your call."),
    "dark": ("Retake photo", "The sample photo is too dark to use."),
}


def _image(product, scenario):
    selected = PRODUCTS.get(product)
    if selected is None or scenario not in ADVICE:
        raise HTTPException(404)
    image = drawing(selected.defect if scenario == "defect" else selected.normal)
    if scenario == "dark":
        return ImageEnhance.Brightness(image).enhance(0.27)
    return image


def build_router(ident, page, redirect):
    router = APIRouter()

    @router.get("/quick-inspection")
    def start(request: Request):
        with session(ident(request)) as stored:
            check = stored.get("quick_check")
            history = stored.get("quick_history", [])[-8:][::-1]
        return page(request, "quick-inspection", products=PRODUCTS, check=check, history=history, advice=ADVICE)

    @router.get("/quick-inspection/image/{product}/{scenario}")
    def sample_image(product: str, scenario: str):
        stream = BytesIO()
        _image(product, scenario).save(stream, format="PNG")
        return Response(stream.getvalue(), media_type="image/png", headers={"Cache-Control": "public, max-age=3600"})

    @router.post("/quick-inspection/start")
    def pick(request: Request, product: str = Form(), scenario: str = Form()):
        if product not in PRODUCTS or scenario not in ADVICE:
            raise HTTPException(400, "Choose a listed sample product and photo.")
        with session(ident(request), write=True) as stored:
            ordinal = stored.get("quick_ordinal", 0) + 1
            stored["quick_ordinal"] = ordinal
            stored["quick_check"] = {
                "lot": f"DEMO-Q{ordinal:03}", "product": product, "scenario": scenario, "captures": 1,
            }
        return redirect("/quick-inspection")

    @router.post("/quick-inspection/retake")
    def retake(request: Request, lot: str = Form()):
        with session(ident(request), write=True) as stored:
            check = stored.get("quick_check")
            if not check or check["lot"] != lot or check["scenario"] != "dark":
                raise HTTPException(409, "Choose the current sample photo to retake.")
            check["scenario"] = "normal"
            check["captures"] += 1
        return redirect("/quick-inspection")

    @router.post("/quick-inspection/confirm")
    def confirm(request: Request, lot: str = Form(), verdict: str = Form()):
        if verdict not in ("Okay", "Defect", "Not sure"):
            raise HTTPException(400, "Choose a human inspection decision.")
        with session(ident(request), write=True) as stored:
            check = stored.get("quick_check")
            if not check or check["lot"] != lot or check["scenario"] == "dark":
                raise HTTPException(409, "Retake the current photo before recording a decision.")
            history = stored.setdefault("quick_history", [])
            history.append(check | {"verdict": verdict, "day": demo_day().isoformat()})
            del history[:-50]
            stored.pop("quick_check")
        return redirect("/quick-inspection")

    return router
