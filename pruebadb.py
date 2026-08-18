import mysql.connector

def bot(entrada_usuario):
    try:
        conexion = mysql.connector.connect(
            host="localhost",
            user="root",
            password="RootAdri@20",
            database="bot_db"
        )
        print("✅ Conexión exitosa")
        cursor = conexion.cursor()
        

        cursor.execute("SELECT palabras_clave, respuesta FROM respuestas")
        filas = cursor.fetchall()
    except mysql.connector.Error as err:
        print(f"❌ Error: {err}")
        return None

    entrada_usuario = entrada_usuario.lower()

    for palabras, respuesta in filas:
            lista_palabras = [p.strip() for p in palabras.lower().split(',')]
            if any(palabra in entrada_usuario for palabra in lista_palabras):
                cursor.close()
                conexion.close()
                return respuesta
                
    cursor.close()
    conexion.close()
def main():
    entrada_usuario = input("Escribe tu pregunta: ")
    respuesta = bot(entrada_usuario)
    if respuesta:
        print(f"Bot: {respuesta}")
    else:
        print("Bot: No tengo una respuesta para eso.")
if __name__ == "__main__":
    main()
    print("Conexión a la base de datos establecida correctamente.")