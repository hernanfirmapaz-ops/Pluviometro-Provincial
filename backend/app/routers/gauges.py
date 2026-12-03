import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, object_session

from ..db import get_db
from ..domain.rain import in_san_luis_region
from ..domain.territory import locate_department
from ..models import AuditLog, Establishment, Gauge, Territory, User
from ..schemas import EstablishmentIn, EstablishmentOut, GaugeIn, GaugeOut, GaugePatch
from ..security import current_user

router = APIRouter(tags=["establecimientos y pluviómetros"])

NOT_FOUND = "No encontrado."  # mismo mensaje para inexistente y ajeno (anti-IDOR)


def owned_establishment(db: Session, user: User, est_id: uuid.UUID) -> Establishment:
    e = db.get(Establishment, est_id)
    if not e or e.owner_user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, NOT_FOUND)
    return e


def owned_gauge(db: Session, user: User, gauge_id: uuid.UUID) -> Gauge:
    g = db.get(Gauge, gauge_id)
    if not g or g.owner_user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, NOT_FOUND)
    return g


def _department(db: Session, lat: float, lon: float):
    """Departamento del punto exacto, solo si ese departamento está cargado en la base."""
    tid = locate_department(lat, lon)
    return tid if tid and db.get(Territory, tid) else None


def _out(g: Gauge) -> GaugeOut:
    o = GaugeOut.model_validate(g)
    o.establishment_name = g.establishment.name
    o.client_name = g.establishment.client_name
    if g.territory_id:
        t = object_session(g).get(Territory, g.territory_id)
        o.department_name = t.name if t else None
    if not in_san_luis_region(g.lat, g.lon):
        o.warnings.append("La ubicación está fuera de la región de trabajo (San Luis). Verificá el punto.")
    return o


@router.get("/establishments", response_model=list[EstablishmentOut])
def list_establishments(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return db.scalars(select(Establishment).where(Establishment.owner_user_id == user.id)
                      .order_by(Establishment.name)).all()


@router.post("/establishments", response_model=EstablishmentOut, status_code=201)
def create_establishment(body: EstablishmentIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    e = Establishment(owner_user_id=user.id, **body.model_dump())
    db.add(e)
    db.flush()
    db.add(AuditLog(actor_user_id=user.id, action="CREATE", entity_type="establishment", entity_id=e.id,
                    after_data=body.model_dump(mode="json")))
    db.commit()
    return e


@router.get("/establishments/{est_id}", response_model=EstablishmentOut)
def get_establishment(est_id: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return owned_establishment(db, user, est_id)


@router.patch("/establishments/{est_id}", response_model=EstablishmentOut)
def patch_establishment(est_id: uuid.UUID, body: EstablishmentIn, user: User = Depends(current_user),
                        db: Session = Depends(get_db)):
    e = owned_establishment(db, user, est_id)
    before = {"name": e.name, "description": e.description, "client_name": e.client_name}
    e.name = body.name
    for f in ("description", "client_name"):          # solo lo que vino en el pedido (no borra lo que no se mandó)
        if f in body.model_fields_set:
            setattr(e, f, getattr(body, f))
    db.add(AuditLog(actor_user_id=user.id, action="UPDATE", entity_type="establishment", entity_id=e.id,
                    before_data=before, after_data=body.model_dump(mode="json")))
    db.commit()
    return e


@router.get("/gauges", response_model=list[GaugeOut])
def list_gauges(user: User = Depends(current_user), db: Session = Depends(get_db)):
    gs = db.scalars(select(Gauge).where(Gauge.owner_user_id == user.id).order_by(Gauge.name)).all()
    return [_out(g) for g in gs]


def _check_instrument(instrument: str, orifice) -> None:
    if instrument == "CONTAINER" and not orifice:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY,
                            "Para un balde o botella indicá el diámetro de la boca (cm): con eso se calculan los mm.")


@router.post("/gauges", response_model=GaugeOut, status_code=201)
def create_gauge(body: GaugeIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    owned_establishment(db, user, body.establishment_id)
    _check_instrument(body.instrument, body.orifice_diameter_cm)
    g = Gauge(owner_user_id=user.id, **body.model_dump())
    g.territory_id = _department(db, g.lat, g.lon)
    db.add(g)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Ya existe un pluviómetro con ese código en el establecimiento.")
    db.add(AuditLog(actor_user_id=user.id, action="CREATE", entity_type="gauge", entity_id=g.id,
                    after_data=body.model_dump(mode="json")))
    db.commit()
    return _out(g)


@router.get("/gauges/{gauge_id}", response_model=GaugeOut)
def get_gauge(gauge_id: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return _out(owned_gauge(db, user, gauge_id))


@router.patch("/gauges/{gauge_id}", response_model=GaugeOut)
def patch_gauge(gauge_id: uuid.UUID, body: GaugePatch, user: User = Depends(current_user),
                db: Session = Depends(get_db)):
    g = owned_gauge(db, user, gauge_id)
    changes = body.model_dump(exclude_unset=True)
    before = {k: getattr(g, k) for k in changes}
    for k, v in changes.items():
        setattr(g, k, v)
    _check_instrument(g.instrument, g.orifice_diameter_cm)
    if "lat" in changes or "lon" in changes:
        if "location_accuracy_m" not in changes:
            g.location_accuracy_m = None  # la precisión anterior ya no corresponde al punto nuevo
        g.territory_id = _department(db, g.lat, g.lon)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Ya existe un pluviómetro con ese código en el establecimiento.")
    db.add(AuditLog(actor_user_id=user.id, action="UPDATE", entity_type="gauge", entity_id=g.id,
                    before_data={k: str(v) for k, v in before.items()},
                    after_data={k: str(v) for k, v in changes.items()}))
    db.commit()
    return _out(g)
