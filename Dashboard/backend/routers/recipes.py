import logging
import os
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from ..database import get_session
from ..generator_service import generator_service
from ..models import GenerateRequest, Recipe, SuppressedRecipe
from ..paths import is_allowed, resolve_allowed
from ..scanner_service import scan_history, scan_recipes

logger = logging.getLogger(__name__)
router = APIRouter(tags=["recipes"])


@router.get("/recipes", response_model=List[Recipe])
def get_recipes(session: Session = Depends(get_session)):
    return session.exec(select(Recipe).order_by(Recipe.directory, Recipe.name)).all()


@router.delete("/recipes/{recipe_id}")
def delete_recipe(recipe_id: int, delete_files: bool = False, session: Session = Depends(get_session)):
    recipe = session.get(Recipe, recipe_id)
    if not recipe:
        raise HTTPException(status_code=404, detail="Recipe not found")
    if delete_files:
        for name in (recipe.xdl_file, recipe.json_file):
            full = os.path.join(recipe.directory, name)
            if not is_allowed(full):
                continue
            path = resolve_allowed(full, must_exist=False)
            try:
                if path.exists():
                    path.unlink()
            except OSError as e:
                raise HTTPException(status_code=500, detail=f"Failed to delete file {path}: {e}")
    session.delete(recipe)
    session.commit()
    return {"deleted": True}


def _find_suppressed(session: Session, directory: str, xdl_file: str, json_file: str):
    return session.exec(
        select(SuppressedRecipe).where(
            SuppressedRecipe.directory == directory,
            SuppressedRecipe.xdl_file == xdl_file,
            SuppressedRecipe.json_file == json_file,
        )
    ).first()


@router.get("/recipes/suppressed", response_model=List[SuppressedRecipe])
def get_suppressed(session: Session = Depends(get_session)):
    return session.exec(select(SuppressedRecipe)).all()


@router.post("/recipes/suppress")
def suppress_recipe(directory: str, xdl_file: str, json_file: str, session: Session = Depends(get_session)):
    if not _find_suppressed(session, directory, xdl_file, json_file):
        session.add(SuppressedRecipe(directory=directory, xdl_file=xdl_file, json_file=json_file))
        session.commit()
    return {"suppressed": True}


@router.post("/recipes/unsuppress")
def unsuppress_recipe(directory: str, xdl_file: str, json_file: str, session: Session = Depends(get_session)):
    existing = _find_suppressed(session, directory, xdl_file, json_file)
    if existing:
        session.delete(existing)
        session.commit()
    return {"unsuppressed": True}


@router.post("/scan")
def trigger_scan():
    scan_history()
    scan_recipes()
    return {"status": "scanned"}


@router.post("/generate")
def generate_experiment(req: GenerateRequest):
    try:
        xdl_content = generator_service.generate_xdl(req.name, req.steps)
        graph_content = generator_service.generate_graph(req.name, req.reagents)
        xdl_path, json_path = generator_service.save_recipe(req.name, xdl_content, graph_content)
    except Exception as e:
        logger.exception("Generation failed")
        raise HTTPException(status_code=400, detail=str(e))
    logger.info("Generated recipe %s at %s", req.name, xdl_path)
    scan_recipes()
    return {
        "status": "success",
        "xdl_path": xdl_path,
        "json_path": json_path,
        "message": f"Generated experiment '{req.name}' successfully.",
    }
