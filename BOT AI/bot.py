import discord
from discord.ext import commands
from model import get_class
import os

intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix='$', intents=intents)


@bot.event
async def on_ready():
    print(f'We have logged in as {bot.user}')


@bot.command()
async def check(ctx):

    if not ctx.message.attachments:
        await ctx.send("Por favor, envía una imagen.")
        return

    for attachment in ctx.message.attachments:

        try:
            # Comprobar que el archivo sea una imagen
            if not attachment.content_type or not attachment.content_type.startswith("image/"):
                await ctx.send("El archivo enviado no es una imagen válida.")
                continue

            # Guardar la imagen
            file_name = attachment.filename
            await attachment.save(file_name)

            # Realizar la inferencia
            resultado = get_class(file_name)

            # Responder al usuario
            await ctx.send(f"Resultado: {resultado}")

        except Exception as e:
            # Informar al usuario si ocurre algún error
            await ctx.send(f"No se pudo procesar la imagen. Error: {e}")

        finally:
            # Eliminar la imagen guardada
            if os.path.exists(attachment.filename):
                os.remove(attachment.filename)


@bot.event
async def on_message(message):

    if message.author == bot.user:
        return

    if message.content.startswith('$hello'):
        await message.channel.send(f'Hola, soy un bot {bot.user}!')

    elif message.content.startswith('$heh'):

        if len(message.content) > 4:
            count_heh = int(message.content[4:])
        else:
            count_heh = 5

        await message.channel.send("he" * count_heh)

    # Permite que funcionen los comandos
    await bot.process_commands(message)


bot.run("TU_TOKEN")