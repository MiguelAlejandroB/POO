"""
Módulo de Payment refactorizado siguiendo principios SOLID.

Esta nueva arquitectura cumple con:
- SRP: Cada clase tiene una única responsabilidad
- OCP: Abierto para extensión, cerrado para modificación
- LSP: Las subclases pueden sustituir a sus clases base
- ISP: Interfaces específicas y segregadas
- DIP: Dependencia de abstracciones, no de implementaciones concretas

Estructura:
- interfaces/: Abstracciones e interfaces
- repositories/: Capa de acceso a datos
- services/: Lógica de negocio
- validators/: Validaciones de datos
- controllers/: Manejo de HTTP
- exceptions/: Excepciones personalizadas
- dependencies.py: Inyección de dependencias
"""

from .controllers.payment_controller import ns_payment
from .dependencies import get_dependencies, get_dependency

# Exportar el namespace para registrarlo en Flask
__all__ = [
    'ns_payment',
    'get_dependencies',
    'get_dependency'
]