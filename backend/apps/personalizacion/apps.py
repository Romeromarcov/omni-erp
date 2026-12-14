from django.apps import AppConfig


class PersonalizacionConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.personalizacion"
    verbose_name = "DSL Personalización"

    def ready(self):
        from django.db.models.signals import post_delete, post_save

        from .dsl import invalidar_cache_config_activa
        from .models import (
            EstadoPersonalizado,
            PersonalizacionConfig as PersonalizacionConfigModel,
            VistaPersonalizada,
        )

        def _invalidar(sender, instance, **kwargs):
            invalidar_cache_config_activa(getattr(instance, "id_empresa_id", None))

        for model_cls in (PersonalizacionConfigModel, EstadoPersonalizado, VistaPersonalizada):
            post_save.connect(_invalidar, sender=model_cls, dispatch_uid=f"omni_pers_inv_save_{model_cls.__name__}")
            post_delete.connect(_invalidar, sender=model_cls, dispatch_uid=f"omni_pers_inv_del_{model_cls.__name__}")
