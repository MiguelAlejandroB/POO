import traceback
from typing import List, Optional
from app.extensions import db
from app.models import Tiers
from app.utils import logger
from ..interfaces import TierRepositoryInterface
from ..exceptions import (
    EntityNotFoundException,
    EntityAlreadyExistsException,
    RepositoryException
)


class TierRepository(TierRepositoryInterface):
    """
    Implementación concreta del repositorio de Tiers.
    Cumple con DIP al implementar la interfaz abstracta.
    Cumple con SRP al manejar solo persistencia de Tiers.
    """
    
    def __init__(self, session=None):
        """Inyección de dependencias opcional para testing"""
        self._session = session or db.session
    
    def find_by_id(self, entity_id: int) -> Optional[Tiers]:
        """Busca un tier por ID"""
        try:
            tier = self._session.query(Tiers).filter(
                Tiers.id == entity_id,
                Tiers.active == 1
            ).first()
            
            if not tier:
                raise EntityNotFoundException("Tier", entity_id)
            
            return tier
            
        except EntityNotFoundException:
            raise
        except Exception as e:
            logger.error(f"Error al buscar tier por ID: {traceback.format_exc()}")
            raise RepositoryException("buscar", "tier", e)
    
    def find_by_name(self, name: str, exact_match: bool = True) -> Optional[Tiers]:
        """Busca un tier por nombre"""
        try:
            query = self._session.query(Tiers).filter(Tiers.active == 1)
            
            if exact_match:
                tier = query.filter(Tiers.name == name).first()
            else:
                # Búsqueda parcial
                tiers = query.filter(Tiers.name.ilike(f"%{name}%")).all()
                return tiers if not exact_match else (tiers[0] if tiers else None)
            
            if not tier and exact_match:
                raise EntityNotFoundException("Tier", name)
            
            return tier
            
        except EntityNotFoundException:
            raise
        except Exception as e:
            logger.error(f"Error al buscar tier por nombre: {traceback.format_exc()}")
            raise RepositoryException("buscar", "tier", e)
    
    def find_by_names_list(self, names: List[str]) -> List[Tiers]:
        """Busca tiers por lista de nombres"""
        try:
            existing_tiers = self._session.query(Tiers).filter(
                Tiers.name.in_(names),
                Tiers.active == 1
            ).all()
            
            return existing_tiers
            
        except Exception as e:
            logger.error(f"Error al buscar tiers por lista de nombres: {traceback.format_exc()}")
            raise RepositoryException("buscar", "tiers", e)
    
    def find_all(self, active_only: bool = True) -> List[Tiers]:
        """Obtiene todos los tiers"""
        try:
            query = self._session.query(Tiers)
            
            if active_only:
                query = query.filter(Tiers.active == 1)
            
            tiers = query.all()
            
            if not tiers:
                raise EntityNotFoundException("Tiers", "ninguno disponible")
            
            return tiers
            
        except EntityNotFoundException:
            raise
        except Exception as e:
            logger.error(f"Error al obtener todos los tiers: {traceback.format_exc()}")
            raise RepositoryException("obtener todos", "tiers", e)
    
    def create(self, name: str) -> Tiers:
        """Crea un nuevo tier"""
        try:
            # Verificar si ya existe
            existing = self._session.query(Tiers).filter(
                Tiers.name == name,
                Tiers.active == 1
            ).first()
            
            if existing:
                raise EntityAlreadyExistsException("Tier", name)
            
            # Crear nuevo tier
            tier = Tiers(name=name)
            self._session.add(tier)
            self._session.flush()  # Flush para obtener el ID sin hacer commit
            
            logger.info(f"Tier creado: {tier.name} (ID: {tier.id})")
            return tier
            
        except (EntityAlreadyExistsException, EntityNotFoundException):
            raise
        except Exception as e:
            logger.error(f"Error al crear tier: {traceback.format_exc()}")
            raise RepositoryException("crear", "tier", e)
    
    def save(self, entity: Tiers) -> Tiers:
        """Guarda cambios en un tier existente"""
        try:
            self._session.add(entity)
            self._session.flush()
            logger.info(f"Tier actualizado: {entity.name} (ID: {entity.id})")
            return entity
            
        except Exception as e:
            logger.error(f"Error al guardar tier: {traceback.format_exc()}")
            raise RepositoryException("guardar", "tier", e)
    
    def update_name(self, tier: Tiers, name: str) -> Tiers:
        """Actualiza el nombre de un tier"""
        try:
            if name and name.strip() and name != "string":
                tier.name = name.strip()
                self._session.flush()
                logger.info(f"Nombre de tier actualizado: {tier.id} -> {name}")
            return tier
            
        except Exception as e:
            logger.error(f"Error al actualizar nombre de tier: {traceback.format_exc()}")
            raise RepositoryException("actualizar nombre", "tier", e)
    
    def delete(self, entity: Tiers) -> None:
        """Elimina un tier (soft delete)"""
        try:
            entity.active = 0
            self._session.flush()
            logger.info(f"Tier eliminado (soft): {entity.name} (ID: {entity.id})")
            
        except Exception as e:
            logger.error(f"Error al eliminar tier: {traceback.format_exc()}")
            raise RepositoryException("eliminar", "tier", e)
    
    def commit(self) -> None:
        """Confirma los cambios en la base de datos"""
        try:
            self._session.commit()
            
        except Exception as e:
            logger.error(f"Error al hacer commit: {traceback.format_exc()}")
            self.rollback()
            raise RepositoryException("commit", "transacción", e)
    
    def rollback(self) -> None:
        """Revierte los cambios pendientes"""
        try:
            self._session.rollback()
            logger.warning("Transacción revertida")
            
        except Exception as e:
            logger.error(f"Error al hacer rollback: {traceback.format_exc()}")
            raise RepositoryException("rollback", "transacción", e)