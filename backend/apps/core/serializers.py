# apps/core/serializers.py
from typing import Any

from rest_framework import serializers

from .models import (
    Departamento,
    Dispositivo,
    Empresa,
    Permisos,
    PoliticaAccesoRol,
    RegistroAuditoria,
    Roles,
    RolPermisos,
    Sucursal,
    UsuarioRoles,
    Usuarios,
)


class BaseModelSerializer(serializers.ModelSerializer):
    """Serializer base para lógica común y validaciones reutilizables."""

    def validate(self, data):
        # Lógica de validación global aquí si aplica
        return super().validate(data)


class EmpresaSerializer(BaseModelSerializer):
    def validate(self, data):
        from apps.contabilidad.models import AsientoContable
        from apps.finanzas.models import Moneda
        from apps.localizacion.registry import normalizar_codigo_pais

        if self.instance is not None:
            campos_monetarios = ("id_moneda_pais", "id_moneda_base", "pais_codigo_iso")
            cambio_monetario = False
            for campo in campos_monetarios:
                if campo not in data:
                    continue
                nuevo_val = data[campo]
                nuevo_cmp = getattr(nuevo_val, "pk", nuevo_val)
                actual_val = getattr(self.instance, campo, None)
                actual_cmp = getattr(actual_val, "pk", actual_val)
                if nuevo_cmp != actual_cmp:
                    cambio_monetario = True
                    break
            if cambio_monetario and AsientoContable.objects.filter(id_empresa=self.instance).exists():
                raise serializers.ValidationError(
                    {
                        "id_moneda_pais": (
                            "No se puede modificar la moneda o país de una empresa que ya tiene asientos contables."
                        )
                    }
                )

        # Validación: identificador fiscal según el país de la empresa (Plan 11 Ola 5)
        if "identificador_fiscal" in data and data["identificador_fiscal"]:
            from types import SimpleNamespace

            from apps.localizacion.services import get_localizacion  # noqa: PLC0415

            id_fisc = str(data["identificador_fiscal"]).strip()
            if "\x00" in id_fisc:
                raise serializers.ValidationError({"identificador_fiscal": "Identificador fiscal inválido."})
            pais_objetivo = data.get("pais_codigo_iso", getattr(self.instance, "pais_codigo_iso", None))
            validador = get_localizacion(
                SimpleNamespace(pais_codigo_iso=pais_objetivo),
                default_pais="VE",
            )["ValidadorFiscal"]
            if not validador.validar(id_fisc, estricto=False):
                raise serializers.ValidationError({"identificador_fiscal": validador.mensaje_error()})
            data["identificador_fiscal"] = validador.normalizar(id_fisc, estricto=False)

        # Validación: la moneda país debe coincidir con el país de la empresa y el país de la moneda
        id_moneda_pais = data.get("id_moneda_pais", getattr(self.instance, "id_moneda_pais", None))
        pais_empresa = data.get("pais_codigo_iso", getattr(self.instance, "pais_codigo_iso", None))
        if id_moneda_pais and pais_empresa:
            try:
                moneda = Moneda.objects.get(
                    id_moneda=id_moneda_pais.id_moneda if hasattr(id_moneda_pais, "id_moneda") else id_moneda_pais
                )
                pais_emp_norm = normalizar_codigo_pais(pais_empresa)
                pais_mon_norm = normalizar_codigo_pais(moneda.pais_codigo_iso)
                if pais_emp_norm not in (None, "GEN") and pais_mon_norm is not None and pais_mon_norm != pais_emp_norm:
                    raise serializers.ValidationError(
                        {
                            "id_moneda_pais": f"La moneda seleccionada ({moneda.codigo_iso}) no corresponde al país de la empresa ({pais_empresa})."
                        }
                    )
            except Moneda.DoesNotExist:
                raise serializers.ValidationError({"id_moneda_pais": "La moneda país seleccionada no existe."})
        return super().validate(data)

    def update(self, instance, validated_data):
        empresa = super().update(instance, validated_data)
        from apps.finanzas.models import MonedaEmpresaActiva

        for mon in (empresa.id_moneda_pais, empresa.id_moneda_base):
            if mon is not None:
                MonedaEmpresaActiva.objects.update_or_create(
                    empresa=empresa,
                    moneda=mon,
                    defaults={"activa": True},
                )
        return empresa

    def validate_modulos_activos(self, value):
        from .services_onboarding import OnboardingError, validar_modulos_contra_plan

        request = self.context.get("request") if isinstance(self.context, dict) else None
        actor = getattr(request, "user", None)
        try:
            return validar_modulos_contra_plan(getattr(self, "instance", None), value, actor=actor)
        except OnboardingError as exc:
            raise serializers.ValidationError(str(exc)) from exc

    def validate_color_primario_pdf(self, value):
        import re

        cleaned = (value or "").strip()
        if not cleaned:
            return "#1B365D"
        if not re.fullmatch(r"#[0-9A-Fa-f]{6}", cleaned):
            raise serializers.ValidationError(
                "El color primario debe tener formato hexadecimal #RRGGBB (ej. #1B365D)."
            )
        return cleaned.upper()

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from apps.finanzas.models import Moneda

        self.fields["id_moneda_pais"] = serializers.PrimaryKeyRelatedField(
            queryset=Moneda.objects.all(),
            required=False,
            allow_null=True,
        )

    id_moneda_pais: Any = serializers.PrimaryKeyRelatedField(read_only=True)
    moneda_pais_codigo_iso = serializers.CharField(source="id_moneda_pais.codigo_iso", read_only=True)
    moneda_pais_nombre = serializers.CharField(source="id_moneda_pais.nombre", read_only=True)

    class Meta:
        model = Empresa
        # SEC-NEW-6: ocultar campos internos de integración del API.
        exclude = ("referencia_externa", "documento_json")
        extra_fields = ["id_moneda_pais", "moneda_pais_codigo_iso", "moneda_pais_nombre"]


class SucursalSerializer(BaseModelSerializer):
    id_sucursal = serializers.UUIDField(read_only=True)
    id_empresa = serializers.UUIDField(source="id_empresa.id_empresa")

    class Meta:
        model = Sucursal
        fields = [
            "id_sucursal",
            "id_empresa",
            "nombre",
            "codigo_sucursal",
            "direccion",
            "telefono",
            "email_contacto",
            "ubicacion_gps_json",
            "activo",
            "fecha_creacion",
            "referencia_externa",
            "documento_json",
        ]

    def validate_id_empresa(self, value):
        from .models import Empresa
        from .viewsets import get_empresas_visible

        request = self.context.get("request")
        if request is not None and getattr(request, "user", None) and request.user.is_authenticated:
            if not get_empresas_visible(request.user).filter(id_empresa=value).exists():
                raise serializers.ValidationError("Empresa no encontrada o sin permisos de acceso.")
            return value

        if not Empresa.objects.filter(id_empresa=value).exists():
            raise serializers.ValidationError("Empresa no encontrada o sin permisos de acceso.")
        return value

    def _resolver_empresa(self, validated_data):
        empresa_id = validated_data.pop("id_empresa", None)
        if isinstance(empresa_id, dict):
            empresa_id = empresa_id.get("id_empresa")
        if empresa_id is None:
            return None
        from .models import Empresa

        return Empresa.objects.get(id_empresa=empresa_id)

    def create(self, validated_data):
        empresa = self._resolver_empresa(validated_data)
        return Sucursal.objects.create(id_empresa=empresa, **validated_data)

    def update(self, instance, validated_data):
        empresa = self._resolver_empresa(validated_data)
        if empresa is not None:
            instance.id_empresa = empresa
        return super().update(instance, validated_data)


class DepartamentoSerializer(BaseModelSerializer):
    class Meta:
        model = Departamento
        # CTF-005: whitelist explícita (defensa en profundidad CWE-915).
        fields = [
            "id_departamento",
            "nombre_departamento",
            "descripcion",
            "departamento_general",
            "id_empresa",
            "activo",
            "fecha_creacion",
            "fecha_actualizacion",
            "referencia_externa",
            "documento_json",
        ]


class UsuariosSerializer(BaseModelSerializer):
    empresas = serializers.SerializerMethodField()
    sucursales = serializers.SerializerMethodField()
    departamentos = serializers.PrimaryKeyRelatedField(
        queryset=Departamento.objects.all(), many=True, required=False, write_only=True
    )
    roles = serializers.SerializerMethodField()
    es_superusuario_omni = serializers.BooleanField(required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        user = getattr(request, "user", None) if request is not None else None
        if (
            user is not None
            and getattr(user, "is_authenticated", False)
            and not getattr(user, "es_superusuario_omni", False)
        ):
            from .viewsets import get_empresas_visible

            empresas = get_empresas_visible(user)
            if "departamentos" in self.fields:
                dep_field = self.fields["departamentos"]
                target = getattr(dep_field, "child_relation", dep_field)
                target.queryset = Departamento.objects.filter(id_empresa__in=empresas)
            if "id_sucursal_predeterminada" in self.fields:
                self.fields["id_sucursal_predeterminada"].queryset = Sucursal.objects.filter(id_empresa__in=empresas)

    def get_empresas(self, obj):
        visibles = self._empresas_visibles_request()
        qs = obj.empresas.all()
        if visibles is not None:
            qs = qs.filter(id_empresa__in=visibles)
        return EmpresaSerializer(qs, many=True, context=self.context).data

    def get_sucursales(self, obj):
        visibles = self._empresas_visibles_request()
        qs = obj.sucursales.all()
        if visibles is not None:
            qs = qs.filter(id_empresa__in=visibles)
        return SucursalSerializer(qs, many=True, context=self.context).data

    def get_roles(self, obj):
        from django.db.models import Q

        from .models import UsuarioRoles

        visibles = self._empresas_visibles_request()
        roles_qs = UsuarioRoles.objects.filter(id_usuario=obj)
        if visibles is not None:
            roles_qs = roles_qs.filter(Q(id_rol__id_empresa_id__in=visibles) | Q(id_rol__id_empresa__isnull=True))
        return [
            {"id": str(ur.id_rol.id_rol), "name": ur.id_rol.nombre_rol} for ur in roles_qs.select_related("id_rol")
        ]

    def _empresas_visibles_request(self):
        request = self.context.get("request")
        user = getattr(request, "user", None) if request is not None else None
        if (
            user is not None
            and getattr(user, "is_authenticated", False)
            and not getattr(user, "es_superusuario_omni", False)
            and not getattr(user, "is_superuser", False)
        ):
            from .viewsets import get_empresas_visible

            return set(get_empresas_visible(user).values_list("id_empresa", flat=True))
        return None

    def validate_departamentos(self, value):
        visibles = self._empresas_visibles_request()
        if visibles is not None:
            for dep in value:
                if dep.id_empresa_id not in visibles:
                    raise serializers.ValidationError("Uno o más departamentos no pertenecen a sus empresas visibles.")
        return value

    def validate_id_sucursal_predeterminada(self, value):
        if value is None:
            return value
        visibles = self._empresas_visibles_request()
        if visibles is not None and value.id_empresa_id not in visibles:
            raise serializers.ValidationError("La sucursal predeterminada no pertenece a sus empresas visibles.")
        return value

    def _validar_password_segura(self, password: str, user_ref: Usuarios) -> None:
        from django.contrib.auth.password_validation import validate_password
        from django.core.exceptions import ValidationError as DjangoValidationError

        try:
            validate_password(password, user=user_ref)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"password": list(exc.messages)}) from exc

    def validate(self, data):
        data = super().validate(data)
        if "password" in data and data["password"] is not None:
            if self.instance is not None:
                user_ref = self.instance
            else:
                user_ref = Usuarios(
                    username=data.get("username", ""),
                    email=data.get("email", ""),
                    first_name=data.get("first_name", ""),
                    last_name=data.get("last_name", ""),
                )
            self._validar_password_segura(data["password"], user_ref)
        return data

    def update(self, instance, validated_data):
        user = self.context["request"].user if "request" in self.context else None
        # Solo superusuarios Omni pueden modificar este campo
        if "es_superusuario_omni" in validated_data:
            if not user or not getattr(user, "es_superusuario_omni", False):
                validated_data.pop("es_superusuario_omni")
        password = validated_data.pop("password", None)
        departamentos = validated_data.pop("departamentos", None)
        if password is not None:
            self._validar_password_segura(password, instance)
        instance = super().update(instance, validated_data)
        if password is not None:
            from .auth_views import revocar_tokens_usuario

            instance.set_password(password)
            instance.save(update_fields=["password"])
            revocar_tokens_usuario(instance)
        elif validated_data.get("is_active") is False:
            from .auth_views import revocar_tokens_usuario

            revocar_tokens_usuario(instance)
        if departamentos is not None and hasattr(instance, "departamentos"):
            instance.departamentos.set(departamentos)
        return instance

    def create(self, validated_data):
        user = self.context["request"].user if "request" in self.context else None
        # Solo superusuarios Omni pueden asignar este campo
        if "es_superusuario_omni" in validated_data:
            if not user or not getattr(user, "es_superusuario_omni", False):
                validated_data.pop("es_superusuario_omni")
        password = validated_data.pop("password", None)
        departamentos = validated_data.pop("departamentos", None)
        if password is not None:
            user_ref = Usuarios(
                username=validated_data.get("username", ""),
                email=validated_data.get("email", ""),
                first_name=validated_data.get("first_name", ""),
                last_name=validated_data.get("last_name", ""),
            )
            self._validar_password_segura(password, user_ref)
        instance = super().create(validated_data)
        if password is not None:
            instance.set_password(password)
        else:
            instance.set_unusable_password()
        instance.save(update_fields=["password"])
        if departamentos is not None and hasattr(instance, "departamentos"):
            instance.departamentos.set(departamentos)
        return instance

    class Meta:
        model = Usuarios
        # H-API-3: whitelist explícita. NUNCA exponer ni aceptar desde el cliente
        # is_superuser, is_staff, last_login, groups ni user_permissions (escalación
        # de privilegios). El hash de password es write_only.
        fields = [
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "is_active",
            "password",
            "empresas",
            "sucursales",
            "departamentos",
            "roles",
            "es_superusuario_omni",
            "id_sucursal_predeterminada",
            "fecha_ultimo_login",
            "date_joined",
            "referencia_externa",
            "documento_json",
        ]
        read_only_fields = ["id", "fecha_ultimo_login", "date_joined", "roles"]
        extra_kwargs = {
            "password": {"write_only": True},  # S#6 — never expose hash in responses
        }


class RolesSerializer(BaseModelSerializer):
    class Meta:
        model = Roles
        # CTF-005: whitelist explícita (defensa en profundidad CWE-915).
        fields = [
            "id_rol",
            "nombre_rol",
            "descripcion",
            "id_empresa",
            "activo",
            "fecha_creacion",
            "fecha_actualizacion",
            "referencia_externa",
            "documento_json",
        ]


class PermisosSerializer(BaseModelSerializer):
    class Meta:
        model = Permisos
        # CTF-005: whitelist explícita (defensa en profundidad CWE-915).
        fields = [
            "id_permiso",
            "codigo_permiso",
            "nombre_permiso",
            "descripcion",
            "modulo",
            "activo",
            "fecha_creacion",
            "fecha_actualizacion",
            "referencia_externa",
            "documento_json",
        ]


class RolPermisosSerializer(BaseModelSerializer):
    # Para mostrar el nombre del rol y el permiso en lugar de solo los IDs
    id_rol_nombre = serializers.CharField(source="id_rol.nombre_rol", read_only=True)
    id_permiso_nombre = serializers.CharField(source="id_permiso.nombre_permiso", read_only=True)

    class Meta:
        model = RolPermisos
        # CTF-005: whitelist explícita (defensa en profundidad CWE-915).
        fields = [
            "id_rol_permiso",
            "id_rol",
            "id_permiso",
            "id_rol_nombre",
            "id_permiso_nombre",
            "fecha_asignacion",
        ]


class UsuarioRolesSerializer(serializers.ModelSerializer):
    # Para mostrar el nombre de usuario y el nombre del rol
    id_usuario_username = serializers.CharField(source="id_usuario.username", read_only=True)
    id_rol_nombre = serializers.CharField(source="id_rol.nombre_rol", read_only=True)

    class Meta:
        model = UsuarioRoles
        # CTF-005: whitelist explícita (defensa en profundidad CWE-915).
        fields = [
            "id_usuario_rol",
            "id_usuario",
            "id_rol",
            "id_usuario_username",
            "id_rol_nombre",
            "fecha_asignacion",
        ]


class RegistroAuditoriaSerializer(serializers.ModelSerializer):
    # Para mostrar el nombre de usuario que realizó la acción
    id_usuario_username = serializers.CharField(source="id_usuario.username", read_only=True)

    class Meta:
        model = RegistroAuditoria
        # CTF-005: whitelist explícita (defensa en profundidad CWE-915).
        fields = [
            "id_log_auditoria",
            "tipo_evento",
            "modulo_afectado",
            "nombre_modelo_afectado",
            "id_registro_afectado",
            "descripcion_accion",
            "cambios_json",
            "fecha_hora_accion",
            "direccion_ip",
            "navegador_info",
            "resultado_evento",
            "mensaje_error",
            "id_empresa",
            "id_usuario",
            "id_usuario_username",
        ]
        read_only_fields = ("fecha_accion",)  # La fecha de acción se genera automáticamente


class DispositivoSerializer(BaseModelSerializer):
    """
    Serializer para el modelo Dispositivo.
    """

    # Campos relacionados
    empresa_nombre = serializers.CharField(source="empresa.nombre_comercial", read_only=True)
    sucursal_nombre = serializers.CharField(source="sucursal.nombre", read_only=True)
    creado_por_username = serializers.CharField(source="creado_por.username", read_only=True)

    # Información de caja física asociada (si existe)
    caja_fisica_id = serializers.UUIDField(source="caja_fisica.id_caja_fisica", read_only=True)
    caja_fisica_nombre = serializers.CharField(source="caja_fisica.nombre", read_only=True)

    class Meta:
        model = Dispositivo
        fields = [
            "id_dispositivo",
            "fingerprint",
            "user_agent",
            "ip_address",
            "nombre_dispositivo",
            "caja_fisica",
            "empresa",
            "sucursal",
            "creado_por",
            "preguntar_crear_caja",
            "ultima_pregunta_caja",
            "activo",
            "fecha_registro",
            "ultimo_login",
            # Campos relacionados
            "empresa_nombre",
            "sucursal_nombre",
            "creado_por_username",
            "caja_fisica_id",
            "caja_fisica_nombre",
        ]
        read_only_fields = ["id_dispositivo", "fecha_registro", "ultimo_login"]

    def create(self, validated_data):
        # Asegurar que el usuario que crea es el que está autenticado
        request = self.context.get("request")
        if request and request.user:
            validated_data["creado_por"] = request.user
        return super().create(validated_data)


# ── Contacto ──────────────────────────────────────────────────────────────────

from .models import ConfiguracionFlujoDocumentos, Contacto  # noqa: E402


class ConfiguracionFlujoDocumentosSerializer(BaseModelSerializer):
    class Meta:
        model = ConfiguracionFlujoDocumentos
        fields = [
            "id_configuracion",
            "id_empresa",
            "tipo_documento",
            "paso",
            "obligatorio",
            "orden",
            "activo",
            "fecha_creacion",
            "fecha_actualizacion",
        ]
        read_only_fields = ["id_configuracion", "id_empresa", "fecha_creacion", "fecha_actualizacion"]


class ContactoSerializer(BaseModelSerializer):
    nombre_completo = serializers.ReadOnlyField()

    class Meta:
        model = Contacto
        fields = [
            "id_contacto",
            "id_empresa",
            "tipo_persona",
            "nombre",
            "apellido",
            "nombre_comercial",
            "nombre_completo",
            "rif",
            "cedula",
            "email",
            "telefono",
            "direccion_fiscal",
            "latitud",
            "longitud",
            "gps_precision_m",
            "gps_capturado_en",
            "es_cliente",
            "es_proveedor",
            "es_empleado",
            "es_usuario",
            "tipo_credito",
            "limite_credito",
            "dias_credito",
            "lista_precio",
            "dias_pago",
            "tipo_contribuyente",
            "tipo_persona_fiscal",
            "es_agente_retencion_iva",
            "porcentaje_retencion_iva",
            "es_agente_retencion_islr",
            "exento_islr",
            "estado",
            "municipio",
            "usuario",
            "activo",
            "fecha_creacion",
        ]
        read_only_fields = ["id_contacto", "id_empresa", "fecha_creacion"]

    def validate_porcentaje_retencion_iva(self, value):
        if value is not None and (value < 0 or value > 100):
            raise serializers.ValidationError("El porcentaje de retención IVA debe estar entre 0 y 100.")
        return value

    def validate(self, attrs):
        attrs = super().validate(attrs)
        rif_val = attrs.get("rif")
        if rif_val:
            if isinstance(rif_val, str) and "\x00" in rif_val:
                raise serializers.ValidationError({"rif": "Identificador fiscal inválido."})
            inst = self.instance
            empresa = getattr(inst, "id_empresa", None) if inst is not None else None
            if empresa is None and hasattr(self, "context"):
                request = self.context.get("request")
                user = getattr(request, "user", None)
                if user is not None and getattr(user, "is_authenticated", False):
                    from .viewsets import get_empresas_visible  # noqa: PLC0415

                    empresa = get_empresas_visible(user).first()
            from apps.localizacion.services import get_localizacion  # noqa: PLC0415

            validador = get_localizacion(empresa, default_pais="VE")["ValidadorFiscal"]
            if not validador.validar(str(rif_val), estricto=False):
                raise serializers.ValidationError({"rif": validador.mensaje_error()})
            attrs["rif"] = validador.normalizar(str(rif_val), estricto=False)
        return attrs


from .models import Notificacion  # noqa: E402


class NotificacionSerializer(BaseModelSerializer):
    class Meta:
        model = Notificacion
        # CTF-005: whitelist explícita (defensa en profundidad CWE-915).
        fields = [
            "id_notificacion",
            "tipo",
            "titulo",
            "mensaje",
            "leida",
            "fecha_lectura",
            "url_accion",
            "metadata",
            "fecha_creacion",
            "fecha_expiracion",
            "id_empresa",
            "id_usuario",
        ]
        read_only_fields = ["id_notificacion", "fecha_creacion"]
        ref_name = "NotificacionCore"  # evita colisión OpenAPI con notificaciones.NotificacionSerializer


class PoliticaAccesoRolSerializer(BaseModelSerializer):
    modulo_display = serializers.CharField(source="get_modulo_display", read_only=True)
    accion_display = serializers.CharField(source="get_accion_display", read_only=True)

    class Meta:
        model = PoliticaAccesoRol
        # CTF-005: whitelist explícita (defensa en profundidad CWE-915).
        fields = [
            "id_politica",
            "id_empresa",
            "id_rol",
            "modulo",
            "modulo_display",
            "accion",
            "accion_display",
            "ambito",
            "alcance",
            "permitido",
            "campos_ocultos",
            "activo",
            "fecha_creacion",
            "fecha_actualizacion",
        ]
        read_only_fields = ["id_politica", "fecha_creacion", "fecha_actualizacion"]

    def validate_campos_ocultos(self, value):
        import re

        if value is None:
            return []
        if not isinstance(value, list):
            raise serializers.ValidationError("campos_ocultos debe ser una lista de cadenas.")
        pattern = re.compile(r"^[a-z][a-z0-9_]{0,63}$")
        normalizados = []
        vistos = set()
        for item in value:
            if not isinstance(item, str) or not pattern.match(item):
                raise serializers.ValidationError(f"Nombre de campo oculto inválido: '{item}'.")
            if item not in vistos:
                vistos.add(item)
                normalizados.append(item)
        return normalizados

    def validate(self, attrs):
        attrs = super().validate(attrs)
        empresa = attrs.get("id_empresa", getattr(self.instance, "id_empresa", None))
        rol = attrs.get("id_rol", getattr(self.instance, "id_rol", None))
        if empresa is not None and rol is not None:
            if rol.id_empresa_id not in (None, empresa.pk):
                raise serializers.ValidationError({"id_rol": "El rol no pertenece a la empresa indicada."})
        return attrs


class PoliticaAccesoItemInputSerializer(serializers.Serializer):
    modulo = serializers.ChoiceField(choices=PoliticaAccesoRol.MODULO_CHOICES)
    accion = serializers.ChoiceField(choices=PoliticaAccesoRol.ACCION_CHOICES)
    ambito = serializers.ChoiceField(choices=PoliticaAccesoRol.AMBITO_CHOICES, default="AMBOS")
    alcance = serializers.ChoiceField(choices=PoliticaAccesoRol.ALCANCE_CHOICES, default="EMPRESA")
    permitido = serializers.BooleanField(default=True)
    campos_ocultos = serializers.ListField(
        child=serializers.RegexField(r"^[a-z][a-z0-9_]{0,63}$"),
        required=False,
        default=list,
    )


class GuardarMatrizAccesoInputSerializer(serializers.Serializer):
    id_empresa = serializers.UUIDField(required=False)
    politicas = PoliticaAccesoItemInputSerializer(many=True)


class AplicarPlantillaInputSerializer(serializers.Serializer):
    id_empresa = serializers.UUIDField(required=False)
    codigo_plantilla = serializers.CharField(max_length=50)


class AsignarPermisosRolInputSerializer(serializers.Serializer):
    permisos_ids = serializers.ListField(child=serializers.UUIDField(), allow_empty=True)


class EvaluarAccesoInputSerializer(serializers.Serializer):
    id_empresa = serializers.UUIDField(required=False)
    modulo = serializers.ChoiceField(choices=PoliticaAccesoRol.MODULO_CHOICES)
    accion = serializers.ChoiceField(choices=PoliticaAccesoRol.ACCION_CHOICES)
    ambito = serializers.ChoiceField(choices=PoliticaAccesoRol.AMBITO_CHOICES, required=False, default="AMBOS")
    alcance_requerido = serializers.ChoiceField(
        choices=PoliticaAccesoRol.ALCANCE_CHOICES, required=False, allow_null=True
    )


class InicializarOperacionInputSerializer(serializers.Serializer):
    pais_codigo_iso = serializers.CharField(max_length=3, required=False, default="VE")
    pais_nombre = serializers.CharField(max_length=100, required=False, allow_blank=True, allow_null=True)
    moneda_base_iso = serializers.CharField(max_length=5, required=False, default="USD")
    moneda_pais_iso = serializers.CharField(max_length=5, required=False, default="VES")
    moneda_referencia_iso = serializers.CharField(
        max_length=5, required=False, allow_blank=True, allow_null=True, default="USDT"
    )
    nombre_sucursal = serializers.CharField(max_length=100, required=False, default="Principal")
    nombre_almacen = serializers.CharField(max_length=100, required=False, default="Almacén Principal")
    nombre_caja = serializers.CharField(max_length=100, required=False, default="Caja Principal")
    activar_contabilidad = serializers.BooleanField(required=False, default=True)
    crear_plan_cuentas = serializers.BooleanField(required=False, default=True)
    contribuyente_iva = serializers.BooleanField(required=False, default=True)
    aplica_igtf = serializers.BooleanField(required=False, default=True)
    modulos_activos = serializers.ListField(
        child=serializers.CharField(max_length=50),
        required=False,
        allow_null=True,
    )


class OnboardingMensajeSerializer(serializers.Serializer):
    role = serializers.ChoiceField(choices=[("user", "Usuario"), ("assistant", "Asistente")], default="user")
    content = serializers.CharField(max_length=4000, allow_blank=True)


class OnboardingChatInputSerializer(serializers.Serializer):
    mensajes = OnboardingMensajeSerializer(many=True)
    borrador_actual = serializers.DictField(required=False, allow_null=True)


class I18nEstadoEtiquetasSerializer(serializers.Serializer):
    guardar = serializers.CharField()
    cancelar = serializers.CharField()
    empresa = serializers.CharField()
    cerrar_sesion = serializers.CharField()


class I18nEstadoResponseSerializer(serializers.Serializer):
    idioma = serializers.ChoiceField(choices=[("es", "es"), ("en", "en")])
    idiomas_soportados = serializers.ListField(child=serializers.CharField())
    saludo = serializers.CharField()
    etiquetas = I18nEstadoEtiquetasSerializer()
