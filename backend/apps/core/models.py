# apps/core/models.py
import hashlib
import re
import uuid
from decimal import Decimal

from apps.core.uuid import uuid7

from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from .base_models import IntegrationFieldsMixin, OmniBaseModel
from .fields import EncryptedTextField
from .validators import normalizar_email, normalizar_telefono


class Empresa(OmniBaseModel, IntegrationFieldsMixin):
    """
    Empresa cliente del ERP. Entidad raíz del multi-tenant.
    fecha_creacion proviene de OmniBaseModel (antes: fecha_registro).
    """

    empresa_matriz = models.ForeignKey(
        "self",
        null=True,
        blank=True,
        related_name="subsidiarias",
        on_delete=models.SET_NULL,
        verbose_name="Empresa Matriz",
    )
    id_empresa = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    nombre_legal = models.CharField(max_length=255, verbose_name="Nombre Legal")
    nombre_comercial = models.CharField(max_length=255, null=True, blank=True, verbose_name="Nombre Comercial")
    identificador_fiscal = models.CharField(max_length=20, blank=True, null=True)
    direccion_fiscal = models.TextField(null=True, blank=True, verbose_name="Dirección Fiscal")
    telefono = models.CharField(max_length=20, null=True, blank=True, verbose_name="Teléfono")
    email_contacto = models.EmailField(null=True, blank=True, verbose_name="Email de Contacto")
    web_url = models.URLField(null=True, blank=True, verbose_name="URL Web")
    logo_url = models.URLField(null=True, blank=True, verbose_name="URL del Logo")
    id_moneda_base = models.ForeignKey(
        "finanzas.Moneda",
        on_delete=models.SET_NULL,
        db_column="id_moneda_base",
        blank=True,
        null=True,
        related_name="empresas_base",
        verbose_name="Moneda Base",
    )
    id_moneda_pais = models.ForeignKey(
        "finanzas.Moneda",
        on_delete=models.SET_NULL,
        db_column="id_moneda_pais",
        blank=True,
        null=True,
        related_name="empresas_moneda_pais",
        verbose_name="Moneda del País",
    )
    pais_codigo_iso = models.CharField(max_length=3, null=True, blank=True, verbose_name="Código ISO del País")
    pais_nombre = models.CharField(max_length=100, null=True, blank=True, verbose_name="Nombre del País")
    tipo_operacion = models.CharField(max_length=50, null=True, blank=True)
    fecha_cierre_estimada = models.DateField(null=True, blank=True)
    contabilidad_auto_aprobar = models.BooleanField(
        default=False,
        help_text="Si True, los asientos contables generados automáticamente se aprueban de inmediato.",
    )
    contabilidad_activa = models.BooleanField(
        default=False,
        help_text=(
            "Si True, la empresa exige contabilidad: una operación sin Mapeo Contable "
            "configurado FALLA en vez de continuar sin asiento (H-BUG-1 / R-CODE-11). "
            "Si False (bodega informal, R-PROD-3), la operación procede sin asiento. "
            "Default False para no romper empresas existentes."
        ),
    )
    # GAP-2 / ADR-007: localización en dos capas, activable por empresa.
    localizacion_legal_activa = models.BooleanField(
        default=True,
        help_text="Capa legal (impuestos/documentos/libros del país). Si False, no aplica IVA/IGTF/etc.",
    )
    localizacion_mercado_activa = models.BooleanField(
        default=True,
        help_text="Capa de mercado (tasas, métodos de pago locales). Activable independientemente.",
    )
    requerir_mfa_admins = models.BooleanField(
        default=False,
        help_text="Si True, se recomienda/exige 2FA TOTP para administradores y superusuarios de esta empresa.",
    )
    modulos_activos = models.JSONField(
        default=list,
        blank=True,
        help_text="Lista de IDs de micro-apps habilitadas para esta empresa (vacío = todas habilitadas).",
    )
    onboarding_completado = models.BooleanField(
        default=False,
        help_text="Indica si la empresa completó la inicialización operativa Día 1.",
    )
    color_primario_pdf = models.CharField(
        max_length=7,
        default="#1B365D",
        blank=True,
        help_text="Color primario hexadecimal (#RRGGBB) para membretes PDF.",
    )
    slogan_pdf = models.CharField(
        max_length=160,
        blank=True,
        default="",
        help_text="Eslogan o subtítulo opcional para el membrete de reportes PDF.",
    )
    pie_pagina_pdf = models.CharField(
        max_length=255,
        blank=True,
        default="",
        help_text="Texto institucional opcional en el pie de página de reportes PDF.",
    )

    class Meta:
        db_table = "empresas"
        verbose_name = "Empresa"
        verbose_name_plural = "Empresas"
        ordering = ["nombre_legal"]

    def __str__(self):
        return self.nombre_comercial if self.nombre_comercial else self.nombre_legal


class Sucursal(OmniBaseModel, IntegrationFieldsMixin):
    sucursal_matriz = models.ForeignKey(
        "self",
        null=True,
        blank=True,
        related_name="subsucursales",
        on_delete=models.SET_NULL,
        verbose_name="Sucursal Matriz",
    )
    id_sucursal = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_empresa = models.ForeignKey(
        Empresa, on_delete=models.CASCADE, db_column="id_empresa", related_name="sucursales", verbose_name="Empresa"
    )
    nombre = models.CharField(max_length=100, verbose_name="Nombre de Sucursal")
    codigo_sucursal = models.CharField(max_length=10, unique=True, verbose_name="Código de Sucursal")
    direccion = models.TextField(null=True, blank=True, verbose_name="Dirección")
    telefono = models.CharField(max_length=20, null=True, blank=True, verbose_name="Teléfono")
    email_contacto = models.EmailField(null=True, blank=True, verbose_name="Email de Contacto")
    ubicacion_gps_json = models.JSONField(null=True, blank=True, verbose_name="Ubicación GPS")

    class Meta:
        db_table = "sucursales"
        verbose_name = "Sucursal"
        verbose_name_plural = "Sucursales"
        unique_together = (("id_empresa", "codigo_sucursal"),)
        ordering = ["id_empresa", "nombre"]

    def __str__(self):
        return f"{self.nombre} ({self.id_empresa.nombre_comercial if self.id_empresa.nombre_comercial else self.id_empresa.nombre_legal})"


class Departamento(OmniBaseModel, IntegrationFieldsMixin):
    departamento_general = models.ForeignKey(
        "self",
        null=True,
        blank=True,
        related_name="subdepartamentos",
        on_delete=models.SET_NULL,
        verbose_name="Dirección General",
    )
    id_departamento = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_empresa = models.ForeignKey(
        Empresa, on_delete=models.CASCADE, db_column="id_empresa", related_name="departamentos", verbose_name="Empresa"
    )
    nombre_departamento = models.CharField(max_length=100, verbose_name="Nombre de Departamento")
    descripcion = models.TextField(null=True, blank=True, verbose_name="Descripción")

    class Meta:
        db_table = "departamentos"
        verbose_name = "Departamento"
        verbose_name_plural = "Departamentos"
        unique_together = (("id_empresa", "nombre_departamento"),)
        ordering = ["id_empresa", "nombre_departamento"]

    def __str__(self):
        return f"{self.nombre_departamento} ({self.id_empresa.nombre_comercial if self.id_empresa.nombre_comercial else self.id_empresa.nombre_legal})"


# 4. Modelo de Usuario Personalizado (Actualizado)
# Extiende AbstractUser para incluir campos adicionales si son necesarios
# y para usar el sistema de autenticación de Django.
class Usuarios(AbstractUser):
    referencia_externa = models.CharField(max_length=100, null=True, blank=True)
    documento_json = models.JSONField(null=True, blank=True)
    # Hereda campos como username, email, first_name, last_name, is_staff, is_active, date_joined, etc.
    # Sobreescribimos el campo id para usar UUIDField como PK
    id = models.UUIDField(primary_key=True, default=uuid7, editable=False)  # Usamos 'id' como PK para AbstractUser
    empresas = models.ManyToManyField(Empresa, related_name="usuarios")
    # Eliminamos el campo 'id_rol' directo aquí, ya que se maneja con la tabla intermedia UsuarioRoles
    sucursales = models.ManyToManyField(Sucursal, related_name="usuarios")
    es_superusuario_omni = models.BooleanField(
        default=False, verbose_name="Es Superusuario Omni ERP"
    )  # Para superadministradores de Omni ERP, no de la empresa cliente.
    id_sucursal_predeterminada = models.ForeignKey(
        "Sucursal",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="usuarios_predeterminados",
        verbose_name="Sucursal predeterminada",
    )
    fecha_ultimo_login = models.DateTimeField(null=True, blank=True, verbose_name="Fecha Último Login")
    # NOTE: token_sesion removed — JWT tokens must not be stored in the DB; use the blacklist table
    # id_empleado = models.ForeignKey(Empleado, on_delete=models.SET_NULL, db_column='id_empleado', blank=True, null=True, related_name='usuario_erp', verbose_name="Empleado Asociado")
    # Nota: La FK a Empleado se añadirá cuando el módulo de rrhh esté implementado.

    @property
    def empresa(self):
        """Devuelve la primera empresa asociada al usuario (convenio de acceso rápido)."""
        return self.empresas.first()

    def get_cajas_virtuales_disponibles(self, empresa=None):
        """
        Retorna las cajas virtuales disponibles para este usuario basado en:
        1. Cajas físicas asignadas al usuario
        2. Cajas virtuales asociadas a esas cajas físicas
        3. Permisos según el tipo de caja (registradora vs matriz/gerencia)

        Args:
            empresa: Filtrar por empresa específica (opcional)

        Returns:
            QuerySet de cajas virtuales disponibles
        """
        from apps.finanzas.models import Caja, CajaFisicaUsuario

        # Obtener cajas físicas asignadas al usuario
        cajas_fisicas_usuario = CajaFisicaUsuario.objects.filter(usuario=self).select_related("caja_fisica")

        if empresa:
            cajas_fisicas_usuario = cajas_fisicas_usuario.filter(caja_fisica__empresa=empresa)

        # Obtener IDs de cajas físicas
        cajas_fisicas_ids = cajas_fisicas_usuario.values_list("caja_fisica", flat=True)

        # Obtener cajas virtuales asociadas a estas cajas físicas
        cajas_virtuales = Caja.objects.filter(caja_fisica__in=cajas_fisicas_ids).select_related(
            "caja_fisica", "moneda"
        )

        # Aplicar filtros de permisos según tipo de caja
        cajas_permitidas = []

        for caja_virtual in cajas_virtuales:
            caja_fisica = caja_virtual.caja_fisica
            if caja_fisica:
                # Verificar permisos del usuario para esta caja física
                asignacion = cajas_fisicas_usuario.filter(caja_fisica=caja_fisica).first()
                if asignacion:
                    tipo_caja = caja_virtual.tipo_caja

                    # Cajas registradoras: cualquier usuario puede acceder
                    if tipo_caja == "REGISTRADORA":
                        cajas_permitidas.append(caja_virtual.id_caja)

                    # Cajas de gerencia y matriz: solo usuarios con permisos específicos
                    elif tipo_caja in ["GERENCIA", "MATRIZ"]:
                        # Aquí se pueden agregar validaciones adicionales de permisos
                        # Por ahora, permitimos acceso si el usuario está asignado a la caja física
                        cajas_permitidas.append(caja_virtual.id_caja)

                    # Otros tipos
                    else:
                        cajas_permitidas.append(caja_virtual.id_caja)

        return Caja.objects.filter(id_caja__in=cajas_permitidas).select_related("caja_fisica", "moneda")

    class Meta:
        db_table = "usuarios"  # Nombre de la tabla en la base de datos
        verbose_name = "Usuario"
        verbose_name_plural = "Usuarios"
        # Añadimos unique_together para username e id_empresa si el username debe ser único por empresa
        # Si el username es globalmente único (como en AbstractUser), no es necesario.
        # Si quieres que el username sea único por empresa, necesitas quitar unique=True de username en AbstractUser
        # y luego añadirlo aquí. Por simplicidad, mantenemos el comportamiento de AbstractUser.
        ordering = ["username"]

    def __str__(self):
        return self.username  # O self.email si lo usas como identificador principal


# 5. Modelo de Roles (Actualizado)
# Define los diferentes roles que los usuarios pueden tener en el sistema (ej. Administrador, Vendedor, Almacenista).
class Roles(OmniBaseModel, IntegrationFieldsMixin):
    """
    Roles de usuario en el sistema.
    Hereda: fecha_creacion, fecha_actualizacion, activo (OmniBaseModel)
            referencia_externa, documento_json (IntegrationFieldsMixin)
    """

    id_rol = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        db_column="id_empresa",
        blank=True,
        null=True,
        related_name="roles_empresa",
        verbose_name="Empresa (Opcional)",
    )  # Puede ser un rol global o específico de la empresa.
    nombre_rol = models.CharField(max_length=100, verbose_name="Nombre de Rol")
    descripcion = models.TextField(blank=True, null=True, verbose_name="Descripción")  # Cambiado a TextField

    class Meta:
        db_table = "roles"
        verbose_name = "Rol"
        verbose_name_plural = "Roles"
        unique_together = (
            ("id_empresa", "nombre_rol"),
        )  # Nombre de rol único por empresa (o global si id_empresa es null)
        ordering = ["nombre_rol"]

    def __str__(self):
        return self.nombre_rol


# 6. Modelo de Permisos (Actualizado)
# Define las acciones o recursos específicos a los que se puede acceder (ej. 'ventas.crear_factura', 'inventario.ver_stock').
class Permisos(OmniBaseModel, IntegrationFieldsMixin):
    """
    Permisos granulares del sistema.
    Hereda: fecha_creacion, fecha_actualizacion, activo (OmniBaseModel)
            referencia_externa, documento_json (IntegrationFieldsMixin)
    """

    id_permiso = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    # id_empresa = models.ForeignKey(Empresa, on_delete=models.CASCADE, db_column='id_empresa', blank=True, null=True, related_name='permisos_empresa', verbose_name="Empresa (Opcional)") # Permisos pueden ser globales o por empresa
    # El esquema original no tenía id_empresa para Permisos, lo mantendremos así por ahora.
    codigo_permiso = models.CharField(
        max_length=100, unique=True, verbose_name="Código de Permiso"
    )  # Ej: ventas.crear_pedido, finanzas.ver_balance.
    nombre_permiso = models.CharField(max_length=255, verbose_name="Nombre de Permiso")
    descripcion = models.TextField(blank=True, null=True, verbose_name="Descripción")  # Cambiado a TextField
    modulo = models.CharField(max_length=50, verbose_name="Módulo Asociado")  # Ej: ventas, finanzas.

    class Meta:
        db_table = "permisos"
        verbose_name = "Permiso"
        verbose_name_plural = "Permisos"
        ordering = ["modulo", "nombre_permiso"]

    def __str__(self):
        return self.nombre_permiso


# 7. Modelo de Relación Rol-Permiso (Muchos a Muchos) (Actualizado)
# Asocia permisos específicos a roles.
class RolPermisos(models.Model):
    id_rol_permiso = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_rol = models.ForeignKey(
        Roles, on_delete=models.CASCADE, db_column="id_rol", related_name="permisos_asignados", verbose_name="Rol"
    )
    id_permiso = models.ForeignKey(
        Permisos,
        on_delete=models.CASCADE,
        db_column="id_permiso",
        related_name="roles_asignados",
        verbose_name="Permiso",
    )
    fecha_asignacion = models.DateTimeField(auto_now_add=True, verbose_name="Fecha de Asignación")

    class Meta:
        db_table = "rol_permisos"
        unique_together = (("id_rol", "id_permiso"),)  # Un rol no puede tener el mismo permiso dos veces
        verbose_name = "Permiso de Rol"
        verbose_name_plural = "Permisos de Roles"
        ordering = ["id_rol__nombre_rol", "id_permiso__nombre_permiso"]

    def __str__(self):
        return f"{self.id_rol.nombre_rol} - {self.id_permiso.nombre_permiso}"


# 8. Modelo de Relación Usuario-Rol (Muchos a Muchos) (Actualizado)
# Asocia usuarios a roles. Un usuario puede tener múltiples roles.
class UsuarioRoles(models.Model):
    id_usuario_rol = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_usuario = models.ForeignKey(
        Usuarios,
        on_delete=models.CASCADE,
        db_column="id_usuario",
        related_name="roles_asignados",
        verbose_name="Usuario",
    )
    id_rol = models.ForeignKey(
        Roles, on_delete=models.CASCADE, db_column="id_rol", related_name="usuarios_asignados", verbose_name="Rol"
    )
    fecha_asignacion = models.DateTimeField(auto_now_add=True, verbose_name="Fecha de Asignación")

    class Meta:
        db_table = "usuario_roles"
        unique_together = (("id_usuario", "id_rol"),)  # Un usuario no puede tener el mismo rol dos veces
        verbose_name = "Rol de Usuario"
        verbose_name_plural = "Roles de Usuarios"
        ordering = ["id_usuario__username", "id_rol__nombre_rol"]

    def __str__(self):
        return f"{self.id_usuario.username} - {self.id_rol.nombre_rol}"


# 9. Modelo de Registro de Auditoría (Actualizado)
# Registra acciones importantes realizadas en el sistema para trazabilidad.
class RegistroAuditoria(models.Model):
    id_log_auditoria = models.UUIDField(primary_key=True, default=uuid7, editable=False)  # PK, UUIDField
    id_empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        db_column="id_empresa",
        related_name="registros_auditoria_empresa",
        verbose_name="Empresa",
    )
    id_usuario = models.ForeignKey(
        Usuarios,
        on_delete=models.SET_NULL,
        db_column="id_usuario",
        blank=True,
        null=True,
        related_name="registros_auditoria_usuario",
        verbose_name="Usuario",
    )
    tipo_evento = models.CharField(
        max_length=50,
        choices=[
            ("LOGIN", "Inicio de Sesión"),
            ("LOGOUT", "Cierre de Sesión"),
            ("CREAR", "Creación"),
            ("ACTUALIZAR", "Actualización"),
            ("ELIMINAR", "Eliminación"),
            ("ACCEDER", "Acceso a Datos"),
            ("ERROR", "Error del Sistema"),
            ("CAMBIO_ESTADO", "Cambio de Estado"),
            ("APROBACION", "Aprobación"),
            ("RECHAZO", "Rechazo"),
            ("PAGO_CONFIRMADO", "Pago Confirmado"),
            ("ENTREGA_REGISTRADA", "Entrega Registrada"),
            ("INCIDENCIA_CREADA", "Incidencia Creada"),
            ("ACCESO_MATRIZ_ACTUALIZADA", "Actualización de Matriz de Acceso"),
            # Añadir más tipos de eventos según sea necesario
        ],
        verbose_name="Tipo de Evento",
    )
    modulo_afectado = models.CharField(max_length=50, verbose_name="Módulo Afectado")  # Ej: 'ventas', 'finanzas'.
    nombre_modelo_afectado = models.CharField(
        max_length=100, null=True, blank=True, verbose_name="Modelo Afectado"
    )  # Ej: 'Factura', 'Producto'.
    id_registro_afectado = models.CharField(
        max_length=255, null=True, blank=True, verbose_name="ID Registro Afectado"
    )  # ID del objeto afectado (puede ser UUID, int, etc.)
    descripcion_accion = models.TextField(
        null=True, blank=True, verbose_name="Descripción de la Acción"
    )  # Detalles legibles de la acción.
    cambios_json = models.JSONField(
        blank=True, null=True, verbose_name="Cambios (JSON)"
    )  # Contiene los datos antiguos y nuevos para acciones de actualización.
    fecha_hora_accion = models.DateTimeField(auto_now_add=True, verbose_name="Fecha y Hora de la Acción")
    direccion_ip = models.GenericIPAddressField(null=True, blank=True, verbose_name="Dirección IP")
    navegador_info = models.TextField(null=True, blank=True, verbose_name="Información del Navegador")
    resultado_evento = models.CharField(
        max_length=20, choices=[("EXITO", "Éxito"), ("FALLO", "Fallo")], verbose_name="Resultado del Evento"
    )
    mensaje_error = models.TextField(null=True, blank=True, verbose_name="Mensaje de Error")
    # id_documento_asociado = models.ForeignKey('gestion_documental.Documento', on_delete=models.SET_NULL, db_column='id_documento_asociado', blank=True, null=True, related_name='registros_auditoria_documento', verbose_name="Documento Asociado")
    # Nota: La FK a Documento se añadirá cuando el módulo de gestion_documental esté implementado.

    class Meta:
        db_table = "registro_auditoria"
        verbose_name = "Registro de Auditoría"
        verbose_name_plural = "Registros de Auditoría"
        ordering = ["-fecha_hora_accion"]  # Ordenar por fecha descendente

    def __str__(self):
        return f"[{self.fecha_hora_accion.strftime('%Y-%m-%d %H:%M')}] {self.id_usuario.username if self.id_usuario else 'N/A'} - {self.tipo_evento} en {self.modulo_afectado}.{self.nombre_modelo_afectado} (ID: {self.id_registro_afectado})"


# 10. Modelo de Dispositivo (Para detección automática y asociación con cajas físicas)
class Dispositivo(models.Model):
    """
    Modelo para registrar dispositivos que acceden al sistema.
    Permite detectar automáticamente dispositivos y asociarlos con cajas físicas.
    """

    id_dispositivo = models.UUIDField(primary_key=True, default=uuid7, editable=False)

    # Identificación única del dispositivo
    fingerprint = models.CharField(
        max_length=255, unique=True, help_text="Hash único generado por el frontend (FingerprintJS)"
    )

    # Información técnica del dispositivo
    user_agent = models.TextField(help_text="User agent del navegador/dispositivo")
    ip_address = models.GenericIPAddressField(null=True, blank=True, help_text="Dirección IP del dispositivo")
    nombre_dispositivo = models.CharField(
        max_length=100, help_text="Nombre descriptivo del dispositivo (generado automáticamente)"
    )

    # Asociación opcional con caja física
    caja_fisica = models.OneToOneField(
        "finanzas.CajaFisica",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="dispositivo",
        help_text="Caja física asociada a este dispositivo",
    )

    # Contexto organizacional
    empresa = models.ForeignKey(
        "Empresa",
        on_delete=models.CASCADE,
        related_name="dispositivos",
        help_text="Empresa a la que pertenece el dispositivo",
    )
    sucursal = models.ForeignKey(
        "Sucursal",
        on_delete=models.CASCADE,
        related_name="dispositivos",
        help_text="Sucursal a la que pertenece el dispositivo",
    )

    # Usuario que registró el dispositivo
    creado_por = models.ForeignKey(
        "Usuarios",
        on_delete=models.CASCADE,
        related_name="dispositivos_creados",
        help_text="Usuario que registró este dispositivo",
    )

    # Control de flujo de creación de caja
    preguntar_crear_caja = models.BooleanField(
        default=True, help_text="Si True, preguntar al usuario si quiere crear caja física en próximos logins"
    )
    ultima_pregunta_caja = models.DateTimeField(
        null=True, blank=True, help_text="Última vez que se preguntó sobre crear caja física"
    )

    # Estado y auditoría
    activo = models.BooleanField(default=True, help_text="Si el dispositivo está activo")
    fecha_registro = models.DateTimeField(auto_now_add=True, help_text="Fecha de registro del dispositivo")
    ultimo_login = models.DateTimeField(auto_now=True, help_text="Último login desde este dispositivo")

    class Meta:
        db_table = "core_dispositivo"
        verbose_name = "Dispositivo"
        verbose_name_plural = "Dispositivos"
        unique_together = ["fingerprint", "empresa"]  # Un fingerprint por empresa
        ordering = ["-ultimo_login"]

    def __str__(self):
        return f"{self.nombre_dispositivo} - {self.empresa.nombre_comercial or self.empresa.nombre_legal}"

    @property
    def tiene_caja_fisica(self):
        """Retorna True si el dispositivo tiene una caja física asociada"""
        return self.caja_fisica is not None

    @property
    def puede_crear_caja_fisica(self):
        """Retorna True si el usuario creador tiene permisos para crear cajas físicas"""
        # Por ahora, solo superusuarios pueden crear cajas
        return getattr(self.creado_por, "es_superusuario_omni", False)

    def marcar_no_preguntar_caja(self):
        """Marca que no se debe volver a preguntar sobre crear caja física"""
        self.preguntar_crear_caja = False
        self.ultima_pregunta_caja = timezone.now()
        self.save()

    @classmethod
    def obtener_o_crear(cls, fingerprint, user_agent, ip_address, empresa, sucursal, usuario):
        """
        Obtiene un dispositivo existente o crea uno nuevo.
        """
        dispositivo, created = cls.objects.get_or_create(
            fingerprint=fingerprint,
            empresa=empresa,
            defaults={
                "user_agent": user_agent,
                "ip_address": ip_address,
                "nombre_dispositivo": cls.generar_nombre_dispositivo(user_agent),
                "sucursal": sucursal,
                "creado_por": usuario,
            },
        )

        # Actualizar último login
        dispositivo.ultimo_login = timezone.now()
        dispositivo.save()

        return dispositivo, created

    @staticmethod
    def generar_nombre_dispositivo(user_agent):
        """
        Genera un nombre descriptivo basado en el user agent.
        """
        if "Windows" in user_agent:
            plataforma = "Windows"
        elif "Mac" in user_agent or "macOS" in user_agent:
            plataforma = "macOS"
        elif "Linux" in user_agent:
            plataforma = "Linux"
        elif "Android" in user_agent:
            plataforma = "Android"
        elif "iPhone" in user_agent or "iPad" in user_agent:
            plataforma = "iOS"
        else:
            plataforma = "Desconocido"

        if "Chrome" in user_agent:
            navegador = "Chrome"
        elif "Firefox" in user_agent:
            navegador = "Firefox"
        elif "Safari" in user_agent:
            navegador = "Safari"
        elif "Edge" in user_agent:
            navegador = "Edge"
        else:
            navegador = "Navegador"

        return f"{navegador} en {plataforma}"


# ─────────────────────────────────────────────────────────────────────────────
# CapabilityToken — autorización granular para el MCP server (ADR-003)
# ─────────────────────────────────────────────────────────────────────────────


def hash_capability_token(raw_token: str | uuid.UUID) -> str:
    """Devuelve el SHA-256 hexadecimal del UUID normalizado de un CapabilityToken."""
    normalized = str(uuid.UUID(str(raw_token).strip())).lower()
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


class CapabilityToken(OmniBaseModel):
    """
    Token de capacidad para acceso externo al MCP server de Omni.

    Principios (ADR-003):
    - Sin acceso por defecto: el tenant activa tokens explícitamente.
    - Scope mínimo: cada token tiene solo los permisos que necesita.
    - Rotación automática: expires_at configurable (default 90 días).
    - Audit log: cada uso queda en LogAuditoria.
    - Revocación inmediata: basta con activo=False.

    Scopes disponibles (formato <modulo>:<operacion>):
      core:read      — leer empresas, usuarios, configuración
      crm:read       — leer clientes
      crm:write      — crear/modificar clientes
      ventas:read    — leer pedidos, facturas, cotizaciones
      ventas:write   — crear/modificar ventas
      inventario:read — leer stock, productos
      cxc:read       — leer cuentas por cobrar, saldos
      cxc:write      — registrar pagos, gestiones de cobranza
      *              — acceso total (solo para tokens internos de sistema)
    """

    # El token en claro solo se devuelve efímeramente en creación; en BD se guarda token_hash.
    token = models.UUIDField(
        default=None,
        null=True,
        blank=True,
        editable=False,
        verbose_name="Token",
        help_text="Token efímero en memoria solo al crear; no se persiste en claro en BD.",
    )
    token_hash = models.CharField(
        max_length=64,
        unique=True,
        db_index=True,
        blank=True,
        default="",
        verbose_name="Hash SHA-256 del token",
    )
    token_prefijo = models.CharField(
        max_length=16,
        blank=True,
        default="",
        verbose_name="Prefijo del token",
    )

    # Tenant owner del token
    empresa = models.ForeignKey(
        "core.Empresa",
        on_delete=models.CASCADE,
        related_name="capability_tokens",
        verbose_name="Empresa",
    )

    # Descripción legible del propósito del token
    nombre = models.CharField(
        max_length=255,
        verbose_name="Nombre del token",
        help_text="Descripción del agente o sistema que usa este token.",
    )

    # Scopes habilitados (lista JSON de strings)
    scopes = models.JSONField(
        default=list,
        verbose_name="Scopes",
        help_text="Lista de scopes habilitados. Ejemplo: ['crm:read', 'ventas:read']",
    )

    # Expiración — None significa no expira
    expires_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Expira en",
        help_text="Fecha de expiración. None = no expira (solo para tokens internos).",
    )

    # Quién creó el token
    creado_por = models.ForeignKey(
        "core.Usuarios",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="tokens_creados",
        verbose_name="Creado por",
    )

    # Último uso (para auditoría)
    ultimo_uso = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Último uso",
    )

    class Meta:
        db_table = "core_capability_token"
        verbose_name = "Capability Token"
        verbose_name_plural = "Capability Tokens"
        ordering = ["-fecha_creacion"]

    def __str__(self):
        prefijo = self.token_prefijo or (str(self.token)[:8] if self.token else "????????")
        return f"{self.nombre} ({prefijo}…) — {self.empresa.nombre_comercial or self.empresa.nombre_legal}"

    def save(self, *args, **kwargs):
        ephemeral_token = None
        if not self.token_hash:
            raw_uuid = str(uuid.UUID(str(self.token))).lower() if self.token else str(uuid7()).lower()
            self.token_hash = hash_capability_token(raw_uuid)
            self.token_prefijo = raw_uuid[:8]
            self.token = None
            ephemeral_token = uuid.UUID(raw_uuid)
        elif self.token is not None:
            self.token = None
        super().save(*args, **kwargs)
        if ephemeral_token is not None:
            # Solo disponible en memoria en la instancia recién creada; reload desde BD verá token=None.
            self.__dict__["token"] = ephemeral_token

    def is_expired(self) -> bool:
        """Retorna True si el token ha expirado."""
        if self.expires_at is None:
            return False
        return timezone.now() > self.expires_at

    @property
    def comodin_autorizado(self) -> bool:
        """M-SEC-9 / SEC-NEW-4: ¿el comodín '*' es efectivo para este token?

        Solo para tokens internos del sistema (sin creador) o creados por un
        superusuario Omni. Un usuario normal NO puede auto-otorgarse acceso total.
        Única fuente de verdad: reusada por has_scope() y por el enforcement MCP.
        """
        if self.creado_por is None:
            return True
        return bool(getattr(self.creado_por, "es_superusuario_omni", False))

    def has_scope(self, scope: str) -> bool:
        """
        Retorna True si el token tiene el scope pedido.

        M-SEC-9: el comodín '*' (acceso total) solo es válido si el token fue
        creado por un superusuario Omni; de lo contrario se ignora y se exige el
        scope explícito. Evita que un token de empresa con '*' escale a acceso
        irrestricto.
        """
        if scope in self.scopes:
            return True
        if "*" in self.scopes:
            return self.comodin_autorizado
        return False

    def mark_used(self) -> None:
        """Actualiza ultimo_uso sin disparar auto_now de fecha_actualizacion."""
        self.ultimo_uso = timezone.now()
        self.save(update_fields=["ultimo_uso"])


# ── Idempotencia (R9 — hardening) ─────────────────────────────────────────────


class ClaveIdempotencia(models.Model):
    """
    Registro de una clave de idempotencia consumida por un endpoint de escritura.

    P1-2 del plan de hardening: en un ERP financiero un doble-submit o un reintento
    de red NO debe duplicar un pago, un abono o una factura. El cliente envía la
    cabecera ``Idempotency-Key`` y el servidor:

    - Si la clave ya existe (misma ``empresa`` + ``usuario`` + ``scope``):
      devuelve la respuesta guardada (mismo status + body) sin re-ejecutar la
      lógica de negocio.
    - Si no existe: registra la clave "en vuelo" y ejecuta la operación dentro de
      la misma transacción atómica, persistiendo el snapshot de la respuesta.
    - Si la misma clave llega con un payload distinto: 422 (la clave se usó para
      otra cosa y no se puede reutilizar).
    - Las claves expiran (TTL ~24h) y se purgan de forma perezosa.

    Aislamiento multi-tenant (R-CODE-1): la unicidad es por ``(empresa, usuario,
    scope, clave)``, así dos tenants (o usuarios) distintos pueden usar la misma
    cadena de clave sin colisionar, y un tenant nunca lee la respuesta de otro.

    No se almacena PII ni secretos: solo un hash SHA-256 del payload (no el payload
    en claro) y el body de la respuesta que el propio cliente ya recibió.
    """

    id_clave_idempotencia = models.UUIDField(primary_key=True, default=uuid7, editable=False)

    empresa = models.ForeignKey(
        "core.Empresa",
        on_delete=models.CASCADE,
        related_name="claves_idempotencia",
        verbose_name="Empresa",
        help_text="Tenant dueño de la clave (R-CODE-1).",
    )

    usuario = models.ForeignKey(
        "core.Usuarios",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="claves_idempotencia",
        verbose_name="Usuario",
        help_text="Usuario que consumió la clave; forma parte de la unicidad.",
    )

    scope = models.CharField(
        max_length=100,
        verbose_name="Scope / endpoint",
        help_text="Identificador del endpoint protegido. Ej: 'cxc:abonar'.",
    )

    clave = models.CharField(
        max_length=255,
        verbose_name="Idempotency-Key",
        help_text="Valor de la cabecera Idempotency-Key enviada por el cliente.",
    )

    payload_hash = models.CharField(
        max_length=64,
        verbose_name="Hash del payload",
        help_text="SHA-256 hex del cuerpo de la petición; detecta reuso de clave con datos distintos.",
    )

    status_respuesta = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        verbose_name="Status HTTP guardado",
        help_text=(
            "Código HTTP de la respuesta original que se reproduce en reintentos. "
            "NULL mientras la operación original está 'en vuelo' (sin commitear)."
        ),
    )

    cuerpo_respuesta = models.JSONField(
        null=True,
        blank=True,
        verbose_name="Cuerpo de la respuesta",
        help_text="Snapshot JSON del body devuelto en la primera ejecución.",
    )

    fecha_creacion = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Fecha de creación",
    )

    expira_en = models.DateTimeField(
        db_index=True,
        default=timezone.now,
        verbose_name="Expira en",
        help_text="Pasada esta fecha la clave deja de ser válida y puede purgarse (TTL ~24h).",
    )

    class Meta:
        db_table = "core_clave_idempotencia"
        verbose_name = "Clave de idempotencia"
        verbose_name_plural = "Claves de idempotencia"
        ordering = ["-fecha_creacion"]
        constraints = [
            models.UniqueConstraint(
                fields=["empresa", "usuario", "scope", "clave"],
                name="uniq_idempotencia_emp_usr_scope_clave",
            ),
        ]

    @property
    def expirada(self) -> bool:
        """True si la clave ya pasó su TTL y debe tratarse como inexistente."""
        return self.expira_en <= timezone.now()

    @classmethod
    def purgar_expiradas(cls, empresa) -> int:
        """
        Limpieza perezosa (sin Celery): borra las claves vencidas del tenant.
        Se invoca de forma oportunista desde el decorador antes de registrar
        una clave nueva; la tabla no crece sin límite.
        """
        borradas, _ = cls.objects.filter(empresa=empresa, expira_en__lte=timezone.now()).delete()
        return borradas

    def __str__(self):
        return f"{self.scope}:{self.clave[:16]}… ({self.empresa_id})"


# ── Contacto Unificado ────────────────────────────────────────────────────────


class Contacto(OmniBaseModel):
    """
    Entidad central de identidad (patrón Odoo).
    Un solo registro puede ser cliente, proveedor, empleado y usuario simultáneamente.
    Reemplaza gradualmente a Cliente, Proveedor y Empleado mediante strangler fig.
    """

    TIPO_PERSONA = [("NATURAL", "Persona Natural"), ("JURIDICA", "Persona Jurídica")]

    id_contacto = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_empresa = models.ForeignKey(Empresa, on_delete=models.CASCADE, related_name="contactos")

    # Identidad
    tipo_persona = models.CharField(max_length=10, choices=TIPO_PERSONA, default="JURIDICA")
    nombre = models.CharField(max_length=255, help_text="Nombre o Razón Social")
    apellido = models.CharField(max_length=255, blank=True, default="")
    nombre_comercial = models.CharField(max_length=255, blank=True, default="")
    rif = models.CharField(max_length=20, blank=True, default="")
    cedula = models.CharField(max_length=20, blank=True, default="")

    # Contacto
    email = models.EmailField(blank=True, default="")
    telefono = models.CharField(max_length=50, blank=True, default="")
    email_normalizado = models.CharField(max_length=254, blank=True, default="")
    telefono_normalizado = models.CharField(max_length=20, blank=True, default="")
    direccion_fiscal = models.TextField(blank=True, default="")

    # Geolocalización (capturada p. ej. desde el bot de Telegram) para ubicar al cliente en mapa/rutas.
    latitud = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitud = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    gps_precision_m = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    gps_capturado_en = models.DateTimeField(null=True, blank=True)

    # Roles booleanos
    es_cliente = models.BooleanField(default=False)
    es_proveedor = models.BooleanField(default=False)
    es_empleado = models.BooleanField(default=False)
    es_usuario = models.BooleanField(default=False)

    # Campos de cliente
    tipo_credito = models.CharField(
        max_length=10,
        choices=[("CONTADO", "Contado"), ("CREDITO", "Crédito")],
        default="CONTADO",
    )
    limite_credito = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    dias_credito = models.PositiveSmallIntegerField(default=0)
    lista_precio = models.ForeignKey(
        "ventas.ListaPrecio",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="contactos",
    )

    # Campos de proveedor
    dias_pago = models.PositiveSmallIntegerField(default=30)

    # Perfil fiscal venezolano (Plan 09 §2.1)
    TIPO_CONTRIBUYENTE_CHOICES = [
        ("ORDINARIO", "Contribuyente Ordinario"),
        ("ESPECIAL", "Contribuyente Especial"),
        ("FORMAL", "Contribuyente Formal"),
        ("EXENTO", "Exento / Exonerado"),
        ("NO_CONTRIBUYENTE", "No Contribuyente"),
    ]
    TIPO_PERSONA_FISCAL_CHOICES = [
        ("PNR", "Persona Natural Residente"),
        ("PNNR", "Persona Natural No Residente"),
        ("PJDO", "Persona Jurídica Domiciliada"),
        ("PJND", "Persona Jurídica No Domiciliada"),
    ]
    tipo_contribuyente = models.CharField(
        max_length=20,
        choices=TIPO_CONTRIBUYENTE_CHOICES,
        default="ORDINARIO",
    )
    tipo_persona_fiscal = models.CharField(
        max_length=6,
        choices=TIPO_PERSONA_FISCAL_CHOICES,
        blank=True,
        default="",
    )
    es_agente_retencion_iva = models.BooleanField(default=False)
    porcentaje_retencion_iva = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal("0.00"),
    )
    es_agente_retencion_islr = models.BooleanField(default=False)
    exento_islr = models.BooleanField(default=False)
    estado = models.CharField(max_length=80, blank=True, default="")
    municipio = models.CharField(max_length=100, blank=True, default="")

    # Enlace opcional a usuario Django
    usuario = models.OneToOneField(
        "Usuarios",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="contacto",
    )

    class Meta:
        db_table = "core_contacto"
        verbose_name = "Contacto"
        verbose_name_plural = "Contactos"
        indexes = [
            models.Index(fields=["id_empresa", "es_cliente"]),
            models.Index(fields=["id_empresa", "es_proveedor"]),
            models.Index(fields=["id_empresa", "email_normalizado"]),
            models.Index(fields=["id_empresa", "telefono_normalizado"]),
            models.Index(fields=["rif"]),
        ]

    def _sincronizar_normalizados(self) -> None:
        self.email_normalizado = normalizar_email(self.email)
        self.telefono_normalizado = normalizar_telefono(self.telefono)

    def clean_fields(self, exclude=None):
        if isinstance(self.email, str):
            self.email = self.email.strip()
        self._sincronizar_normalizados()
        super().clean_fields(exclude=exclude)

    def clean(self):
        super().clean()
        self._sincronizar_normalizados()

    def save(self, *args, **kwargs):
        self._sincronizar_normalizados()
        update_fields = kwargs.get("update_fields")
        if update_fields is not None:
            uf = set(update_fields)
            if "email" in uf:
                uf.add("email_normalizado")
            if "telefono" in uf:
                uf.add("telefono_normalizado")
            kwargs["update_fields"] = list(uf)
        super().save(*args, **kwargs)

    def __str__(self):
        if self.nombre_comercial:
            return self.nombre_comercial
        if self.tipo_persona == "NATURAL":
            return f"{self.nombre} {self.apellido}".strip()
        return self.nombre

    @property
    def nombre_completo(self) -> str:
        if self.tipo_persona == "NATURAL":
            return f"{self.nombre} {self.apellido}".strip()
        return self.nombre_comercial or self.nombre


# ─────────────────────────────────────────────────────────────────────────────
# M6: Configuración de flujo de documentos por empresa
# ─────────────────────────────────────────────────────────────────────────────


class ConfiguracionFlujoDocumentos(OmniBaseModel):
    """
    Permite a cada empresa definir qué pasos del ciclo ventas/compras son
    obligatorios y en qué orden deben ejecutarse.

    Ejemplo de uso:
        - VENTAS / COTIZACION / obligatorio=False / orden=1
        - VENTAS / PEDIDO      / obligatorio=True  / orden=2
        - VENTAS / NOTA_ENTREGA/ obligatorio=True  / orden=3
        - VENTAS / FACTURA     / obligatorio=True  / orden=4

    Si 'obligatorio=False' el paso puede omitirse; si no existe registro para
    un paso, se asume obligatorio (comportamiento conservador).
    """

    TIPO_DOCUMENTO = [
        ("VENTAS", "Ciclo de Ventas"),
        ("COMPRAS", "Ciclo de Compras"),
    ]

    PASOS_VENTAS = [
        ("COTIZACION", "Cotización"),
        ("PEDIDO", "Pedido / Nota de Venta"),
        ("NOTA_ENTREGA", "Nota de Entrega"),
        ("FACTURA", "Factura Fiscal"),
    ]

    PASOS_COMPRAS = [
        ("SOLICITUD", "Solicitud de Compra"),
        ("ORDEN_COMPRA", "Orden de Compra"),
        ("RECEPCION", "Recepción de Mercancía"),
        ("FACTURA_COMPRA", "Factura de Compra"),
    ]

    PASOS = PASOS_VENTAS + PASOS_COMPRAS

    id_configuracion = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        related_name="configuraciones_flujo",
        db_index=True,
    )
    tipo_documento = models.CharField(max_length=10, choices=TIPO_DOCUMENTO)
    paso = models.CharField(max_length=20, choices=PASOS)
    obligatorio = models.BooleanField(
        default=True,
        help_text="Si es False, este paso puede omitirse en el flujo.",
    )
    orden = models.PositiveSmallIntegerField(
        default=1,
        help_text="Orden relativo de ejecución dentro del tipo de documento.",
    )

    class Meta:
        db_table = "core_configuracion_flujo_documentos"
        unique_together = [["id_empresa", "tipo_documento", "paso"]]
        ordering = ["tipo_documento", "orden"]
        verbose_name = "Configuración de Flujo de Documentos"
        verbose_name_plural = "Configuraciones de Flujo de Documentos"

    def __str__(self):
        estado = "obligatorio" if self.obligatorio else "opcional"
        return f"{self.id_empresa} | {self.tipo_documento} | {self.paso} ({estado}, orden {self.orden})"


# ─────────────────────────────────────────────────────────────────────────────
# M10-T4: Notificaciones in-app
# ─────────────────────────────────────────────────────────────────────────────


class Notificacion(models.Model):
    """
    Notificación in-app para usuarios del sistema.

    Almacena alertas generadas por el sistema (agentes, flujos, vencimientos)
    que el frontend puede consultar via polling o SSE.
    """

    TIPO_CHOICES = [
        ("INFO", "Información"),
        ("ALERTA", "Alerta"),
        ("ADVERTENCIA", "Advertencia"),
        ("ERROR", "Error"),
        ("EXITO", "Éxito"),
        ("COBRANZA", "Cobranza"),
        ("INVENTARIO", "Inventario"),
        ("SISTEMA", "Sistema"),
    ]

    id_notificacion = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_empresa = models.ForeignKey(
        "Empresa",
        on_delete=models.CASCADE,
        related_name="notificaciones",
    )
    id_usuario = models.ForeignKey(
        "Usuarios",
        on_delete=models.CASCADE,
        related_name="notificaciones",
        null=True,
        blank=True,
        help_text="Si None, la notificación es para todos los usuarios de la empresa.",
    )
    tipo = models.CharField(max_length=20, choices=TIPO_CHOICES, default="INFO")
    titulo = models.CharField(max_length=200)
    mensaje = models.TextField()
    leida = models.BooleanField(default=False, db_index=True)
    fecha_lectura = models.DateTimeField(null=True, blank=True)
    url_accion = models.CharField(
        max_length=500,
        blank=True,
        default="",
        help_text="URL relativa de la acción vinculada (ej. /compras/ordenes/123/).",
    )
    metadata = models.JSONField(
        default=dict,
        blank=True,
        help_text="Datos adicionales para el frontend (ids de referencia, etc.).",
    )
    fecha_creacion = models.DateTimeField(auto_now_add=True, db_index=True)
    fecha_expiracion = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Si se establece, la notificación se oculta después de esta fecha.",
    )

    class Meta:
        db_table = "core_notificacion"
        ordering = ["-fecha_creacion"]
        indexes = [
            models.Index(fields=["id_empresa", "id_usuario", "leida"]),
            models.Index(fields=["id_empresa", "tipo", "fecha_creacion"]),
        ]
        verbose_name = "Notificación"
        verbose_name_plural = "Notificaciones"

    def __str__(self):
        return f"[{self.tipo}] {self.titulo}"

    def marcar_leida(self):
        from django.utils import timezone

        self.leida = True
        self.fecha_lectura = timezone.now()
        self.save(update_fields=["leida", "fecha_lectura"])


def crear_notificacion(
    empresa,
    titulo: str,
    mensaje: str,
    tipo: str = "INFO",
    usuario=None,
    url_accion: str = "",
    metadata: dict | None = None,
) -> "Notificacion":
    """
    Helper para crear notificaciones desde cualquier parte del sistema.

    Args:
        empresa:    instancia de Empresa.
        titulo:     Título breve de la notificación.
        mensaje:    Cuerpo del mensaje.
        tipo:       Tipo de notificación (INFO, ALERTA, etc.).
        usuario:    Instancia de Usuarios (opcional; si None = broadcast empresa).
        url_accion: URL relativa de acción vinculada.
        metadata:   Dict con datos adicionales.

    Returns:
        Instancia de Notificacion creada.
    """
    return Notificacion.objects.create(
        id_empresa=empresa,
        id_usuario=usuario,
        tipo=tipo,
        titulo=titulo,
        mensaje=mensaje,
        url_accion=url_accion,
        metadata=metadata or {},
    )


class ConfiguracionMFA(OmniBaseModel):
    """
    Configuración 2FA/TOTP por usuario (RFC 6238, Plan 05 P3-1).

    Almacena el secreto TOTP cifrado con Fernet (``EncryptedTextField``) y
    códigos de respaldo de un solo uso hasheados con PBKDF2-SHA256.
    """

    id = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    usuario = models.OneToOneField(
        "Usuarios",
        on_delete=models.CASCADE,
        related_name="configuracion_mfa",
        verbose_name="Usuario",
    )
    secret = EncryptedTextField(blank=True, default="", verbose_name="Secreto TOTP cifrado")
    habilitado = models.BooleanField(default=False, verbose_name="MFA habilitado")
    confirmado_en = models.DateTimeField(null=True, blank=True, verbose_name="Confirmado en")
    codigos_respaldo = models.JSONField(
        default=list,
        blank=True,
        verbose_name="Códigos de respaldo (PBKDF2)",
    )
    ultimo_paso_totp = models.BigIntegerField(
        null=True,
        blank=True,
        verbose_name="Último contador TOTP aceptado (anti-replay)",
    )

    class Meta:
        db_table = "core_configuracion_mfa"
        verbose_name = "Configuración MFA"
        verbose_name_plural = "Configuraciones MFA"

    def __str__(self) -> str:
        estado = "activo" if self.habilitado else "pendiente"
        return f"MFA({self.usuario_id}, {estado})"


_CAMPO_OCULTO_RE = re.compile(r"^[a-z][a-z0-9_]{0,63}$")


class PoliticaAccesoRol(OmniBaseModel):
    """
    Política granular RBAC/ABAC por Rol × Módulo × Acción × Ámbito × Alcance (Plan 09 Fase 7.1).

    Permite gobernar visibilidad dual (FISCAL / GERENCIAL / AMBOS), alcance de datos
    (PROPIO / SUCURSAL / ALMACEN / EMPRESA) y ocultamiento de campos sensibles por rol.
    """

    MODULO_CHOICES = [
        ("ventas", "Ventas"),
        ("compras", "Compras"),
        ("inventario", "Inventario"),
        ("contabilidad", "Contabilidad"),
        ("finanzas", "Finanzas"),
        ("tesoreria", "Tesorería"),
        ("fiscal", "Fiscal / SENIAT"),
        ("nomina", "Nómina"),
        ("crm", "CRM"),
        ("despacho", "Despacho / Logística"),
        ("core", "Core / Administración"),
        ("pos", "Punto de Venta (POS)"),
    ]
    ACCION_CHOICES = [
        ("VER", "Ver"),
        ("CREAR", "Crear"),
        ("EDITAR", "Editar"),
        ("ELIMINAR", "Eliminar"),
        ("APROBAR", "Aprobar"),
        ("EXPORTAR", "Exportar"),
        ("ANULAR", "Anular"),
    ]
    AMBITO_CHOICES = [
        ("FISCAL", "Fiscal"),
        ("GERENCIAL", "Gerencial"),
        ("AMBOS", "Ambos (Fiscal y Gerencial)"),
    ]
    ALCANCE_CHOICES = [
        ("PROPIO", "Solo registros propios"),
        ("SUCURSAL", "Por sucursal asignada"),
        ("ALMACEN", "Por almacén asignado"),
        ("EMPRESA", "Toda la empresa"),
    ]

    id_politica = models.UUIDField(primary_key=True, default=uuid7, editable=False)
    id_empresa = models.ForeignKey(
        Empresa,
        on_delete=models.CASCADE,
        db_column="id_empresa",
        related_name="politicas_acceso_rol",
        verbose_name="Empresa",
    )
    id_rol = models.ForeignKey(
        Roles,
        on_delete=models.CASCADE,
        db_column="id_rol",
        related_name="politicas_acceso",
        verbose_name="Rol",
    )
    modulo = models.CharField(max_length=50, choices=MODULO_CHOICES, verbose_name="Módulo")
    accion = models.CharField(max_length=32, choices=ACCION_CHOICES, verbose_name="Acción")
    ambito = models.CharField(max_length=16, choices=AMBITO_CHOICES, default="AMBOS", verbose_name="Ámbito")
    alcance = models.CharField(max_length=16, choices=ALCANCE_CHOICES, default="EMPRESA", verbose_name="Alcance")
    permitido = models.BooleanField(default=True, verbose_name="Permitido")
    campos_ocultos = models.JSONField(default=list, blank=True, verbose_name="Campos Ocultos")

    class Meta:
        db_table = "core_politica_acceso_rol"
        verbose_name = "Política de Acceso de Rol"
        verbose_name_plural = "Políticas de Acceso de Roles"
        unique_together = (("id_empresa", "id_rol", "modulo", "accion"),)
        indexes = [
            models.Index(fields=["id_empresa", "id_rol"]),
            models.Index(fields=["id_empresa", "modulo", "accion"]),
        ]
        ordering = ["modulo", "accion"]

    def clean(self) -> None:
        super().clean()
        if self.id_rol_id and self.id_empresa_id:
            if self.id_rol.id_empresa_id not in (None, self.id_empresa_id):
                raise ValidationError({"id_rol": "El rol no pertenece a la empresa de la política."})

        campos = self.campos_ocultos
        if campos is None:
            self.campos_ocultos = []
            return
        if not isinstance(campos, list):
            raise ValidationError({"campos_ocultos": "campos_ocultos debe ser una lista de nombres de campo."})
        normalizados: list[str] = []
        vistos: set[str] = set()
        for item in campos:
            if not isinstance(item, str) or not _CAMPO_OCULTO_RE.match(item):
                raise ValidationError(
                    {
                        "campos_ocultos": (
                            f"Campo inválido '{item}'. Use snake_case en minúsculas (^[a-z][a-z0-9_]{{0,63}}$)."
                        )
                    }
                )
            if item not in vistos:
                vistos.add(item)
                normalizados.append(item)
        self.campos_ocultos = normalizados

    def __str__(self) -> str:
        estado = "PERMITIR" if self.permitido else "DENEGAR"
        return f"{self.id_rol_id} [{self.modulo}:{self.accion}] {estado} ({self.ambito}/{self.alcance})"
