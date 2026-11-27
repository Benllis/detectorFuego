"""Imágenes SINTÉTICAS (no son un carnet real) para probar el pipeline de OCR sin usar datos de nadie."""
import io

from PIL import Image, ImageDraw, ImageFont

from app import carnet

FUENTE = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"


def mrz_valida(rut="123456785", doc="A12345678", vence="301231"):
    c = carnet.digito_oaci
    l1 = "IDCHL" + doc + str(c(doc)) + rut.ljust(15, "<")
    l2 = "900101" + str(c("900101")) + "M" + vence + str(c(vence)) + "CHL" + "<" * 11
    l2 += str(c(l1[5:30] + l2[:7] + l2[8:15] + l2[18:29]))
    return [l1, l2, "PEREZ<<JUAN".ljust(30, "<")]


def _jpg(img):
    b = io.BytesIO(); img.save(b, "JPEG", quality=90); return b.getvalue()


def frente(rut_texto="12.345.678-5"):
    im = Image.new("RGB", (1200, 760), "#dfe8ef"); d = ImageDraw.Draw(im)
    f = ImageFont.truetype(FUENTE, 44); g = ImageFont.truetype(FUENTE, 30)
    d.text((60, 50), "REPUBLICA DE CHILE", font=f, fill="#101820")
    d.text((60, 120), "CEDULA DE IDENTIDAD", font=g, fill="#101820")
    d.text((60, 260), "APELLIDOS", font=g, fill="#445"); d.text((60, 300), "PEREZ GONZALEZ", font=f, fill="#101820")
    d.text((60, 400), "NOMBRES", font=g, fill="#445"); d.text((60, 440), "JUAN ANDRES", font=f, fill="#101820")
    d.text((60, 560), "RUN " + rut_texto, font=f, fill="#101820")
    return _jpg(im)


def dorso(lineas):
    im = Image.new("RGB", (1200, 760), "#e8e4da"); d = ImageDraw.Draw(im)
    g = ImageFont.truetype(FUENTE, 28); f = ImageFont.truetype(FUENTE, 40)
    d.text((60, 60), "FECHA DE EMISION 01 ENE 2020", font=g, fill="#223")
    d.text((60, 120), "LUGAR DE NACIMIENTO SANTIAGO", font=g, fill="#223")
    for i, l in enumerate(lineas):
        d.text((50, 470 + i * 70), l, font=f, fill="#000")
    return _jpg(im)
