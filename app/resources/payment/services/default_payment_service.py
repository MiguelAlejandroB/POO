from typing import Dict, Tuple
from http import HTTPStatus
from app.utils import logger
from ..interfaces import (
    ItemRepositoryInterface,
    TierRepositoryInterface,
    PaymentRelationshipRepositoryInterface
)


class DefaultPaymentService:
    """
    Servicio para crear configuración por defecto de payments.
    Cumple con SRP: Solo maneja creación de datos por defecto.
    Cumple con DIP: Depende de abstracciones.
    """
    
    # Configuración por defecto (podría venir de un archivo de configuración)
    DEFAULT_TIERS = ['basico', 'profesional', 'empresarial']
    
    DEFAULT_ITEMS = [
        {
            'name': 'plantas',
            'pricing': {
                'basico': 0.01,
                'profesional': 0.008,
                'empresarial': 0.005
            }
        },
        {
            'name': 'muestreadores',
            'pricing': {
                'basico': 5,
                'profesional': 5,
                'empresarial': 5
            }
        },
        {
            'name': 'administradores',
            'pricing': {
                'basico': 15,
                'profesional': 15,
                'empresarial': 15
            }
        }
    ]
    
    def __init__(
        self,
        item_repository: ItemRepositoryInterface,
        tier_repository: TierRepositoryInterface,
        relationship_repository: PaymentRelationshipRepositoryInterface
    ):
        """
        Constructor con inyección de dependencias.
        
        Args:
            item_repository: Implementación de ItemRepositoryInterface
            tier_repository: Implementación de TierRepositoryInterface
            relationship_repository: Implementación de PaymentRelationshipRepositoryInterface
        """
        self._item_repo = item_repository
        self._tier_repo = tier_repository
        self._relationship_repo = relationship_repository
    
    def create_default_payment(self) -> Tuple[Dict, HTTPStatus]:
        """
        Crea la configuración por defecto de tiers, items y sus relaciones.
        
        Returns:
            Tupla con respuesta y código HTTP
        """
        try:
            # Verificar si ya existen los tiers por defecto
            existing_tiers = self._tier_repo.find_by_names_list(self.DEFAULT_TIERS)
            
            if existing_tiers:
                existing_names = [tier.name for tier in existing_tiers]
                return {
                    'status': False,
                    'message': f"Ya existen los siguientes Tiers por defecto: {', '.join(existing_names)}"
                }, HTTPStatus.BAD_REQUEST
            
            # Crear tiers
            created_tiers = {}
            for tier_name in self.DEFAULT_TIERS:
                tier = self._tier_repo.create(name=tier_name)
                created_tiers[tier_name] = tier
                logger.info(f"Tier por defecto creado: {tier_name} (ID: {tier.id})")
            
            # Crear items
            created_items = {}
            for item_config in self.DEFAULT_ITEMS:
                item = self._item_repo.create(
                    name=item_config['name'],
                    pricing=item_config['pricing']
                )
                created_items[item_config['name']] = item
                logger.info(f"Item por defecto creado: {item_config['name']} (ID: {item.id})")
            
            # Crear relaciones (payment por defecto)
            payment_id = self._relationship_repo.get_next_payment_id()
            payment_name = "Plan Default"
            
            created_relations = []
            for tier_name, tier in created_tiers.items():
                for item_name, item in created_items.items():
                    relation = self._relationship_repo.create_relationship(
                        payment_id=payment_id,
                        tier_id=tier.id,
                        item_id=item.id,
                        payment_name=payment_name
                    )
                    
                    created_relations.append({
                        'tier': tier_name,
                        'item': item_name,
                        'relation_id': relation.id
                    })
            
            # Commit de todas las transacciones
            self._relationship_repo.commit()
            
            logger.info(
                f"Configuración por defecto creada: "
                f"{len(created_tiers)} tiers, "
                f"{len(created_items)} items, "
                f"{len(created_relations)} relaciones"
            )
            
            return {
                'status': True,
                'message': 'Configuración por defecto creada exitosamente',
                'data': {
                    'payment_id': payment_id,
                    'payment_name': payment_name,
                    'tiers_created': list(created_tiers.keys()),
                    'items_created': list(created_items.keys()),
                    'relations_created': len(created_relations)
                }
            }, HTTPStatus.CREATED
            
        except Exception as e:
            # Rollback en caso de error
            self._relationship_repo.rollback()
            logger.error(f"Error al crear configuración por defecto: {str(e)}")
            
            return {
                'status': False,
                'message': f"Error al crear configuración por defecto: {str(e)}"
            }, HTTPStatus.INTERNAL_SERVER_ERROR