from decimal import Decimal

from django.db import models
from django.utils import timezone


class Cliente(models.Model):
    identificacion = models.CharField(max_length=20, unique=True)
    nombre = models.CharField(max_length=100)
    apellido = models.CharField(max_length=100)
    telefono = models.CharField(max_length=20)
    correo = models.EmailField()

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Cliente"
        verbose_name_plural = "Clientes"
        ordering = ['nombre', 'apellido']

    def __str__(self):
        return f"{self.nombre} {self.apellido} - {self.identificacion}"


class Vehiculo(models.Model):
    cliente = models.ForeignKey(Cliente, on_delete=models.CASCADE, related_name='vehiculos')
    placa = models.CharField(max_length=10, unique=True)
    marca = models.CharField(max_length=50)
    modelo = models.CharField(max_length=50)
    color = models.CharField(max_length=30)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Vehículo"
        verbose_name_plural = "Vehículos"
        ordering = ['placa']

    def __str__(self):
        return f"{self.marca} {self.modelo} - {self.placa} ({self.cliente.nombre})"


class Espacio(models.Model):
    ESTADO_CHOICES = [
        ('DISPONIBLE', 'Disponible'),
        ('OCUPADO', 'Ocupado'),
    ]

    numero = models.CharField(max_length=10, unique=True)
    estado = models.CharField(
        max_length=10,
        choices=ESTADO_CHOICES,
        default='DISPONIBLE'
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Espacio"
        verbose_name_plural = "Espacios"
        ordering = ['numero']

    def __str__(self):
        return f"Espacio {self.numero} - {self.get_estado_display()}"


class Tarifa(models.Model):
    nombre = models.CharField(max_length=100)
    valor_por_hora = models.DecimalField(max_digits=8, decimal_places=2)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Tarifa"
        verbose_name_plural = "Tarifas"
        ordering = ['nombre']

    def __str__(self):
        return f"{self.nombre} - ${self.valor_por_hora}/hora"


class Ingreso(models.Model):
    ESTADO_CHOICES = [
        ('ACTIVO', 'Activo'),
        ('FINALIZADO', 'Finalizado'),
    ]

    vehiculo = models.ForeignKey(Vehiculo, on_delete=models.CASCADE, related_name='ingresos')
    espacio = models.ForeignKey(Espacio, on_delete=models.SET_NULL, null=True, blank=True, related_name='ingresos')
    tarifa = models.ForeignKey(Tarifa, on_delete=models.SET_NULL, null=True, blank=True, related_name='ingresos')
    fecha_entrada = models.DateTimeField(auto_now_add=True)
    fecha_salida = models.DateTimeField(null=True, blank=True)
    estado = models.CharField(
        max_length=10,
        choices=ESTADO_CHOICES,
        default='ACTIVO'
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Ingreso"
        verbose_name_plural = "Ingresos"
        ordering = ['-fecha_entrada']

    def __str__(self):
        return f"Ingreso {self.id} - {self.vehiculo.placa} ({self.get_estado_display()})"

    def duracion_horas(self):
        if not self.fecha_entrada:
            return Decimal('0.00')
        end = self.fecha_salida or timezone.now()
        total_seconds = (end - self.fecha_entrada).total_seconds()
        horas = Decimal(total_seconds / 3600).quantize(Decimal('0.01'))
        return max(horas, Decimal('0.00'))

    def calcular_total(self):
        if not self.tarifa or not self.fecha_salida:
            return None
        total = self.duracion_horas() * self.tarifa.valor_por_hora
        return total.quantize(Decimal('0.01'))

    def save(self, *args, **kwargs):
        previous = None
        if self.pk:
            try:
                previous = self.__class__.objects.select_related('espacio').get(pk=self.pk)
            except self.__class__.DoesNotExist:
                previous = None

        if self.estado == 'FINALIZADO' and self.fecha_salida is None:
            self.fecha_salida = timezone.now()

        super().save(*args, **kwargs)

        if previous and previous.espacio and previous.espacio != self.espacio:
            if previous.espacio.estado != 'DISPONIBLE':
                previous.espacio.estado = 'DISPONIBLE'
                previous.espacio.save()

        if self.espacio:
            if self.estado == 'ACTIVO' and self.espacio.estado != 'OCUPADO':
                self.espacio.estado = 'OCUPADO'
                self.espacio.save()
            elif self.estado == 'FINALIZADO' and self.espacio.estado != 'DISPONIBLE':
                self.espacio.estado = 'DISPONIBLE'
                self.espacio.save()


class Cobro(models.Model):
    METODO_PAGO_CHOICES = [
        ('EFECTIVO', 'Efectivo'),
        ('TARJETA', 'Tarjeta'),
        ('TRANSFERENCIA', 'Transferencia'),
    ]

    ESTADO_CHOICES = [
        ('PENDIENTE', 'Pendiente'),
        ('PAGADO', 'Pagado'),
    ]

    ingreso = models.ForeignKey(Ingreso, on_delete=models.CASCADE, related_name='cobros')
    total = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    metodo_pago = models.CharField(max_length=20, choices=METODO_PAGO_CHOICES)
    estado = models.CharField(max_length=10, choices=ESTADO_CHOICES, default='PENDIENTE')
    fecha_pago = models.DateTimeField(auto_now_add=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Cobro"
        verbose_name_plural = "Cobros"
        ordering = ['-fecha_pago']

    def __str__(self):
        return f"Cobro {self.id} - ${self.total or '0.00'} ({self.get_estado_display()})"

    def calcular_total(self):
        return self.ingreso.calcular_total() if self.ingreso else None

    def save(self, *args, **kwargs):
        if self.ingreso:
            self.total = self.calcular_total()
        super().save(*args, **kwargs)