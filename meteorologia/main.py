import discord
from discord.ext import commands
import requests
import pyttsx3

# Inicializar el bot
intents = discord.Intents.default()
intents.message_content = True  # Para leer mensajes
bot = commands.Bot(command_prefix="!", intents=intents)

engine = pyttsx3.init()
engine.setProperty("rate", 125)
engine.setProperty("volume", 1.0)

# Manejador de comando !start
@bot.command()
async def start(ctx):
    await ctx.send("¡Hola! Soy un bot que anuncia el pronóstico del tiempo.")

    


def get_weather(city:str) -> str:
    base_url = f"https://wttr.in/{city}?format=%C+%t"
    response = requests.get(base_url)
    if response.status_code == 200:
        return response.text.strip()
    else:
        return "No se pudo obtener el pronóstico del tiempo."

@bot.command()
async def weather(ctx, *, city: str):
    weather_info = get_weather(city)
    text = f"El pronóstico del tiempo para {city} es: {weather_info}"
    await ctx.send(text)

    engine.say(text)
    engine.runAndWait()
    engine.stop()


# Iniciar el bot
bot.run("MTU2ODM3MDMxOTA2NzA1NDIyMQ.Gh82tZ._dsJGji2z4wQ0Qj5NBJdZsX3KRC-WlgzoEv2m0")

