import traceback
from typing import List, Optional, Any
from sqlalchemy.sql import func
from app.extensions import db
from app.models import Tiers_items
from app.utils import logger
from ..interfaces import PaymentRelationshipRepositoryInterface
from ..exceptions import (
    EntityNotFoundException,
    RelationshipNotFoundException,
    RepositoryException
)


class PaymentRelationshipRepository(PaymentRelationshipRepositoryInterface):
    """
    Implementación concreta del repositorio de relaciones Payment-Tier-Item.
    Cumple con DIP al implementar la interfaz abstracta.
    Cumple con SRP al manejar solo persistencia de relaciones.
    """
    
    def __init__(self, session=None):
        """Inyección de dependencias opcional para testing"""
        self._session = session or db.session
    
    def find_by_id(self, entity_id: int) -> Optional[Tiers_items]:
        """Busca una relación por ID"""
        try:
            relation = self._session.query(Tiers_items).filter(
                Tiers_items.id == entity_id,
                Tiers_items.active == 1
            ).first()
            
            if not relation:
                raise EntityNotFoundException("Relación", entity_id)
            
            return relation
            
        except EntityNotFoundException:
            raise
        except Exception as e:
            logger.error(f"Error al buscar relación por ID: {traceback.format_exc()}")
            raise RepositoryException("buscar", "relación", e)
    
    def find_all(self, active_only: bool = True) -> List[Tiers_items]:
        """Obtiene todas las relaciones"""
        try:
            query = self._session.query(Tiers_items)
            
            if active_only:
                query = query.filter(Tiers_items.active == 1)
            
            relations = query.all()
            
            if not relations:
                raise RelationshipNotFoundException()
            
            return relations
            
        except RelationshipNotFoundException:
            raise
        except Exception as e:
            logger.error(f"Error al obtener todas las relaciones: {traceback.format_exc()}")
            raise RepositoryException("obtener todas", "relaciones", e)
    
    def find_by_payment_id(self, payment_id: int, tier_id: Optional[int] = None,
                           item_id: Optional[int] = None) -> List[Tiers_items]:
        """Busca relaciones por payment_id con filtros opcionales"""
        try:
            query = self._session.query(Tiers_items).filter(
                Tiers_items.payment_id == payment_id,
                Tiers_items.active == 1
            )
            
            if tier_id and tier_id != 0:
                query = query.filter(Tiers_items.tier_id == tier_id)
            
            if item_id and item_id != 0:
                query = query.filter(Tiers_items.item_id == item_id)
            
            relations = query.all()
            
            if not relations:
                raise RelationshipNotFoundException(payment_id, tier_id, item_id)
            
            return relations
            
        except RelationshipNotFoundException:
            raise
        except Exception as e:
            logger.error(f"Error al buscar relaciones por payment_id: {traceback.format_exc()}")
            raise RepositoryException("buscar relaciones", "payment", e)
    
    def find_by_tier_id(self, tier_id: int, payment_id: Optional[int] = None) -> List[Tiers_items]:
        """Busca relaciones por tier_id"""
        try:
            query = self._session.query(Tiers_items).filter(
                Tiers_items.tier_id == tier_id,
                Tiers_items.active == 1
            )
            
            if payment_id:
                query = query.filter(Tiers_items.payment_id == payment_id)
            
            relations = query.all()
            
            if not relations:
                raise RelationshipNotFoundException(payment_id, tier_id)
            
            return relations
            
        except RelationshipNotFoundException:
            raise
        except Exception as e:
            logger.error(f"Error al buscar relaciones por tier_id: {traceback.format_exc()}")
            raise RepositoryException("buscar relaciones", "tier", e)
    
    def find_by_item_id(self, item_id: int, tier_id: Optional[int] = None,
                        payment_id: Optional[int] = None) -> List[Tiers_items]:
        """Busca relaciones por item_id"""
        try:
            query = self._session.query(Tiers_items).filter(
                Tiers_items.item_id == item_id,
                Tiers_items.active == 1
            )
            
            if tier_id:
                query = query.filter(Tiers_items.tier_id == tier_id)
            
            if payment_id:
                query = query.filter(Tiers_items.payment_id == payment_id)
            
            relations = query.all()
            
            if not relations:
                raise RelationshipNotFoundException(payment_id, tier_id, item_id)
            
            return relations
            
        except RelationshipNotFoundException:
            raise
        except Exception as e:
            logger.error(f"Error al buscar relaciones por item_id: {traceback.format_exc()}")
            raise RepositoryException("buscar relaciones", "item", e)
    
    def create_relationship(self, payment_id: int, tier_id: int, 
                          item_id: int, payment_name: str) -> Tiers_items:
        """Crea una nueva relación"""
        try:
            relation = Tiers_items(
                payment_id=payment_id,
                tier_id=tier_id,
                item_id=item_id,
                payment_name=payment_name
            )
            
            self._session.add(relation)
            self._session.flush()
            
            logger.info(f"Relación creada: Payment {payment_id}, Tier {tier_id}, Item {item_id}")
            return relation
            
        except Exception as e:
            logger.error(f"Error al crear relación: {traceback.format_exc()}")
            raise RepositoryException("crear", "relación", e)
    
    def get_next_payment_id(self) -> int:
        """Obtiene el siguiente ID disponible para payment"""
        try:
            last_payment = self._session.query(
                func.max(Tiers_items.payment_id)
            ).scalar()
            
            return (last_payment or 0) + 1
            
        except Exception as e:
            logger.error(f"Error al obtener siguiente payment_id: {traceback.format_exc()}")
            raise RepositoryException("obtener", "siguiente payment_id", e)
    
    def get_all_payment_ids(self) -> List[int]:
        """Obtiene todos los IDs de payment únicos"""
        try:
            payment_ids = self._session.query(
                Tiers_items.payment_id
            ).filter(
                Tiers_items.active == 1
            ).distinct().all()
            
            if not payment_ids:
                raise EntityNotFoundException("Payments", "ninguno disponible")
            
            return [pid[0] for pid in payment_ids]
            
        except EntityNotFoundException:
            raise
        except Exception as e:
            logger.error(f"Error al obtener IDs de payment: {traceback.format_exc()}")
            raise RepositoryException("obtener", "payment IDs", e)
    
    def update_tier_in_relationships(self, relationships: List[Tiers_items], new_tier_id: int) -> None:
        """Actualiza el tier_id en múltiples relaciones"""
        try:
            for relation in relationships:
                relation.tier_id = new_tier_id
            
            self._session.flush()
            logger.info(f"Actualizadas {len(relationships)} relaciones con nuevo tier_id: {new_tier_id}")
            
        except Exception as e:
            logger.error(f"Error al actualizar tier en relaciones: {traceback.format_exc()}")
            raise RepositoryException("actualizar tier", "relaciones", e)
    
    def update_item_in_relationships(self, relationships: List[Tiers_items], new_item_id: int) -> None:
        """Actualiza el item_id en múltiples relaciones"""
        try:
            for relation in relationships:
                relation.item_id = new_item_id
            
            self._session.flush()
            logger.info(f"Actualizadas {len(relationships)} relaciones con nuevo item_id: {new_item_id}")
            
        except Exception as e:
            logger.error(f"Error al actualizar item en relaciones: {traceback.format_exc()}")
            raise RepositoryException("actualizar item", "relaciones", e)
    
    def update_payment_name(self, relationships: List[Tiers_items], new_name: str) -> None:
        """Actualiza el payment_name en múltiples relaciones"""
        try:
            for relation in relationships:
                relation.payment_name = new_name
            
            self._session.flush()
            logger.info(f"Actualizadas {len(relationships)} relaciones con nuevo payment_name: {new_name}")
            
        except Exception as e:
            logger.error(f"Error al actualizar payment_name: {traceback.format_exc()}")
            raise RepositoryException("actualizar payment_name", "relaciones", e)
    
    def save(self, entity: Tiers_items) -> Tiers_items:
        """Guarda cambios en una relación existente"""
        try:
            self._session.add(entity)
            self._session.flush()
            return entity
            
        except Exception as e:
            logger.error(f"Error al guardar relación: {traceback.format_exc()}")
            raise RepositoryException("guardar", "relación", e)
    
    def delete(self, entity: Tiers_items) -> None:
        """Elimina una relación (soft delete)"""
        try:
            entity.active = 0
            self._session.flush()
            logger.info(f"Relación eliminada (soft): ID {entity.id}")
            
        except Exception as e:
            logger.error(f"Error al eliminar relación: {traceback.format_exc()}")
            raise RepositoryException("eliminar", "relación", e)
    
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