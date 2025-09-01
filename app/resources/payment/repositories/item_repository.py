import traceback
from typing import List, Optional, Dict, Any
from app.extensions import db
from app.models import Items
from app.utils import logger
from ..interfaces import ItemRepositoryInterface
from ..exceptions import (
    EntityNotFoundException, 
    EntityAlreadyExistsException,
    RepositoryException
)


class ItemRepository(ItemRepositoryInterface):
    """
    Implementación concreta del repositorio de Items.
    Cumple con DIP al implementar la interfaz abstracta.
    Cumple con SRP al manejar solo persistencia de Items.
    """
    
    def __init__(self, session=None):
        """Inyección de dependencias opcional para testing"""
        self._session = session or db.session
    
    def find_by_id(self, entity_id: int) -> Optional[Items]:
        """Busca un item por ID"""
        try:
            item = self._session.query(Items).filter(
                Items.id == entity_id,
                Items.active == 1
            ).first()
            
            if not item:
                raise EntityNotFoundException("Item", entity_id)
            
            return item
            
        except EntityNotFoundException:
            raise
        except Exception as e:
            logger.error(f"Error al buscar item por ID: {traceback.format_exc()}")
            raise RepositoryException("buscar", "item", e)
    
    def find_by_name(self, name: str, exact_match: bool = True) -> Optional[Items]:
        """Busca un item por nombre"""
        try:
            query = self._session.query(Items).filter(Items.active == 1)
            
            if exact_match:
                item = query.filter(Items.name == name).first()
            else:
                # Búsqueda parcial
                items = query.filter(Items.name.ilike(f"%{name}%")).all()
                return items if not exact_match else (items[0] if items else None)
            
            if not item and exact_match:
                raise EntityNotFoundException("Item", name)
            
            return item
            
        except EntityNotFoundException:
            raise
        except Exception as e:
            logger.error(f"Error al buscar item por nombre: {traceback.format_exc()}")
            raise RepositoryException("buscar", "item", e)
    
    def find_all(self, active_only: bool = True) -> List[Items]:
        """Obtiene todos los items"""
        try:
            query = self._session.query(Items)
            
            if active_only:
                query = query.filter(Items.active == 1)
            
            items = query.all()
            
            if not items:
                raise EntityNotFoundException("Items", "ninguno disponible")
            
            return items
            
        except EntityNotFoundException:
            raise
        except Exception as e:
            logger.error(f"Error al obtener todos los items: {traceback.format_exc()}")
            raise RepositoryException("obtener todos", "items", e)
    
    def create(self, name: str, pricing: Dict) -> Items:
        """Crea un nuevo item"""
        try:
            # Verificar si ya existe
            existing = self._session.query(Items).filter(
                Items.name == name,
                Items.active == 1
            ).first()
            
            if existing:
                raise EntityAlreadyExistsException("Item", name)
            
            # Crear nuevo item
            item = Items(name=name, pricing=pricing)
            self._session.add(item)
            self._session.flush()  # Flush para obtener el ID sin hacer commit
            
            logger.info(f"Item creado: {item.name} (ID: {item.id})")
            return item
            
        except (EntityAlreadyExistsException, EntityNotFoundException):
            raise
        except Exception as e:
            logger.error(f"Error al crear item: {traceback.format_exc()}")
            raise RepositoryException("crear", "item", e)
    
    def save(self, entity: Items) -> Items:
        """Guarda cambios en un item existente"""
        try:
            self._session.add(entity)
            self._session.flush()
            logger.info(f"Item actualizado: {entity.name} (ID: {entity.id})")
            return entity
            
        except Exception as e:
            logger.error(f"Error al guardar item: {traceback.format_exc()}")
            raise RepositoryException("guardar", "item", e)
    
    def update_name(self, item: Items, name: str) -> Items:
        """Actualiza el nombre de un item"""
        try:
            if name and name.strip() and name != "string":
                item.name = name.strip()
                self._session.flush()
                logger.info(f"Nombre de item actualizado: {item.id} -> {name}")
            return item
            
        except Exception as e:
            logger.error(f"Error al actualizar nombre de item: {traceback.format_exc()}")
            raise RepositoryException("actualizar nombre", "item", e)
    
    def update_pricing(self, item: Items, pricing: Dict) -> Items:
        """Actualiza el pricing de un item"""
        try:
            if pricing and pricing != {}:
                item.pricing = pricing
                self._session.flush()
                logger.info(f"Pricing de item actualizado: {item.id}")
            return item
            
        except Exception as e:
            logger.error(f"Error al actualizar pricing de item: {traceback.format_exc()}")
            raise RepositoryException("actualizar pricing", "item", e)
    
    def delete(self, entity: Items) -> None:
        """Elimina un item (soft delete)"""
        try:
            entity.active = 0
            self._session.flush()
            logger.info(f"Item eliminado (soft): {entity.name} (ID: {entity.id})")
            
        except Exception as e:
            logger.error(f"Error al eliminar item: {traceback.format_exc()}")
            raise RepositoryException("eliminar", "item", e)
    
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