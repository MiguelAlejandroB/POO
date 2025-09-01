"""
Módulo de Dependency Injection.
Cumple con DIP: Invierte las dependencias usando un contenedor.
Cumple con SRP: Solo maneja la creación y configuración de dependencias.
"""

from typing import Dict, Any
from functools import lru_cache
from .repositories import (
    ItemRepository,
    TierRepository,
    PaymentRelationshipRepository
)
from .services import (
    ItemService,
    TierService,
    PaymentService,
    DefaultPaymentService
)


class DependencyContainer:
    """
    Contenedor de dependencias que maneja la creación e inyección.
    Implementa el patrón Singleton para mantener una sola instancia.
    """
    
    _instance = None
    _dependencies = {}
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialize_dependencies()
        return cls._instance
    
    def _initialize_dependencies(self):
        """Inicializa todas las dependencias del sistema"""
        
        # Crear repositorios (capa de datos)
        item_repository = ItemRepository()
        tier_repository = TierRepository()
        relationship_repository = PaymentRelationshipRepository()
        
        # Crear servicios (capa de negocio) con inyección de dependencias
        item_service = ItemService(repository=item_repository)
        
        tier_service = TierService(repository=tier_repository)
        
        payment_service = PaymentService(
            item_repository=item_repository,
            tier_repository=tier_repository,
            relationship_repository=relationship_repository
        )
        
        default_service = DefaultPaymentService(
            item_repository=item_repository,
            tier_repository=tier_repository,
            relationship_repository=relationship_repository
        )
        
        # Almacenar todas las dependencias
        self._dependencies = {
            # Repositorios
            'item_repository': item_repository,
            'tier_repository': tier_repository,
            'relationship_repository': relationship_repository,
            
            # Servicios
            'item_service': item_service,
            'tier_service': tier_service,
            'payment_service': payment_service,
            'default_service': default_service
        }
    
    def get(self, dependency_name: str) -> Any:
        """
        Obtiene una dependencia por nombre.
        
        Args:
            dependency_name: Nombre de la dependencia
            
        Returns:
            La instancia de la dependencia solicitada
            
        Raises:
            KeyError: Si la dependencia no existe
        """
        if dependency_name not in self._dependencies:
            raise KeyError(f"Dependencia '{dependency_name}' no encontrada")
        
        return self._dependencies[dependency_name]
    
    def get_all(self) -> Dict[str, Any]:
        """
        Obtiene todas las dependencias.
        
        Returns:
            Diccionario con todas las dependencias
        """
        return self._dependencies.copy()
    
    def reset(self):
        """
        Reinicia el contenedor (útil para testing).
        """
        self._dependencies.clear()
        self._initialize_dependencies()
    
    def override(self, dependency_name: str, instance: Any):
        """
        Sobrescribe una dependencia (útil para testing con mocks).
        
        Args:
            dependency_name: Nombre de la dependencia
            instance: Nueva instancia a usar
        """
        self._dependencies[dependency_name] = instance


@lru_cache(maxsize=1)
def get_container() -> DependencyContainer:
    """
    Obtiene la instancia única del contenedor de dependencias.
    Usa caché para mejorar el rendimiento.
    
    Returns:
        Instancia del contenedor de dependencias
    """
    return DependencyContainer()


def get_dependencies() -> Dict[str, Any]:
    """
    Función de conveniencia para obtener todas las dependencias.
    
    Returns:
        Diccionario con todas las dependencias disponibles
    """
    return get_container().get_all()


def get_dependency(name: str) -> Any:
    """
    Función de conveniencia para obtener una dependencia específica.
    
    Args:
        name: Nombre de la dependencia
        
    Returns:
        La instancia de la dependencia solicitada
    """
    return get_container().get(name)


# Para testing: funciones para configurar mocks
def override_dependency(name: str, mock_instance: Any):
    """
    Sobrescribe una dependencia con un mock para testing.
    
    Args:
        name: Nombre de la dependencia
        mock_instance: Instancia mock a usar
    """
    get_container().override(name, mock_instance)


def reset_dependencies():
    """
    Reinicia todas las dependencias a su estado original.
    Útil después de tests que usan mocks.
    """
    get_container().reset()
    get_dependencies.cache_clear()
    get_container.cache_clear()


# Exportar funciones principales
__all__ = [
    'get_container',
    'get_dependencies',
    'get_dependency',
    'override_dependency',
    'reset_dependencies'
]