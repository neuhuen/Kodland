historial = []

operaciones = {
    "Registrar venta", "Mostrar ventas", "Buscar venta por nombre", "calcular total de ventas","Mostrar producto mas costoso", "Salir"
}
ventas = []

# Funcion para anotar ventas
def anotar_venta(producto, precio, cantidad, subtotal):
    producto = input("Ingrese el nombre del producto: ")
    precio = float(input("Ingrese el precio del producto: "))
    cantidad = int(input("Ingrese la cantidad vendida: "))
    subtotal = precio * cantidad
    ventas.append((producto, precio, cantidad, subtotal))
    return producto, precio, cantidad, subtotal

# Función para mostrar las ventas
def mostrar_ventas():
    for venta in ventas:
        print(venta)
        return ventas


