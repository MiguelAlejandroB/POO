from abc import ABC, abstractmethod
from typing import List, Optional, Dict, Any, Tuple
from http import HTTPStatus


class BaseRepositoryInterface(ABC):
    """Interface base para todos los repositorios"""
    
    @abstractmethod
    def find_by_id(self, entity_id: int) -> Optional[Any]:
        """Busca una entidad por ID"""
        pass
    
    @abstractmethod
    def find_all(self, active_only: bool = True) -> List[Any]:
        """Busca todas las entidades"""
        pass
    
    @abstractmethod
    def save(self, entity: Any) -> Any:
        """Guarda una entidad"""
        pass
    
    @abstractmethod
    def delete(self, entity: Any) -> None:
        """Elimina una entidad (soft delete)"""
        pass
    
    @abstractmethod
    def commit(self) -> None:
        """Confirma los cambios en la base de datos"""
        pass
    
    @abstractmethod
    def rollback(self) -> None:
        """Revierte los cambios pendientes"""
        pass


class ItemRepositoryInterface(BaseRepositoryInterface):
    """Interface para el repositorio de Items"""
    
    @abstractmethod
    def find_by_name(self, name: str, exact_match: bool = True) -> Optional[Any]:
        """Busca un item por nombre"""
        pass
    
    @abstractmethod
    def create(self, name: str, pricing: Dict) -> Any:
        """Crea un nuevo item"""
        pass
    
    @abstractmethod
    def update_name(self, item: Any, name: str) -> Any:
        """Actualiza el nombre de un item"""
        pass
    
    @abstractmethod
    def update_pricing(self, item: Any, pricing: Dict) -> Any:
        """Actualiza el pricing de un item"""
        pass


class TierRepositoryInterface(BaseRepositoryInterface):
    """Interface para el repositorio de Tiers"""
    
    @abstractmethod
    def find_by_name(self, name: str, exact_match: bool = True) -> Optional[Any]:
        """Busca un tier por nombre"""
        pass
    
    @abstractmethod
    def find_by_names_list(self, names: List[str]) -> List[Any]:
        """Busca tiers por lista de nombres"""
        pass
    
    @abstractmethod
    def create(self, name: str) -> Any:
        """Crea un nuevo tier"""
        pass
    
    @abstractmethod
    def update_name(self, tier: Any, name: str) -> Any:
        """Actualiza el nombre de un tier"""
        pass


class PaymentRelationshipRepositoryInterface(BaseRepositoryInterface):
    """Interface para el repositorio de relaciones Payment-Tier-Item"""
    
    @abstractmethod
    def find_by_payment_id(self, payment_id: int, tier_id: Optional[int] = None, 
                           item_id: Optional[int] = None) -> List[Any]:
        """Busca relaciones por payment_id con filtros opcionales"""
        pass
    
    @abstractmethod
    def find_by_tier_id(self, tier_id: int, payment_id: Optional[int] = None) -> List[Any]:
        """Busca relaciones por tier_id"""
        pass
    
    @abstractmethod
    def find_by_item_id(self, item_id: int, tier_id: Optional[int] = None,
                        payment_id: Optional[int] = None) -> List[Any]:
        """Busca relaciones por item_id"""
        pass
    
    @abstractmethod
    def create_relationship(self, payment_id: int, tier_id: int, 
                          item_id: int, payment_name: str) -> Any:
        """Crea una nueva relación"""
        pass
    
    @abstractmethod
    def get_next_payment_id(self) -> int:
        """Obtiene el siguiente ID disponible para payment"""
        pass
    
    @abstractmethod
    def get_all_payment_ids(self) -> List[int]:
        """Obtiene todos los IDs de payment únicos"""
        pass
    
    @abstractmethod
    def update_tier_in_relationships(self, relationships: List[Any], new_tier_id: int) -> None:
        """Actualiza el tier_id en múltiples relaciones"""
        pass
    
    @abstractmethod
    def update_item_in_relationships(self, relationships: List[Any], new_item_id: int) -> None:
        """Actualiza el item_id en múltiples relaciones"""
        pass
    
    @abstractmethod
    def update_payment_name(self, relationships: List[Any], new_name: str) -> None:
        """Actualiza el payment_name en múltiples relaciones"""
        pass