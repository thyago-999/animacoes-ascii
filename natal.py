from math import pi, sin
from inverno import Cena, reproduzir

FPS = 60
DURACAO = 20
cena = Cena()


def pinheiro(t):
    tela = cena.noite(t)
    cena.neve(tela, t, fundo=True)

    giro = t * pi / 10
    altura = min(1, t / 4.8)
    cena.tronco(tela, altura)

    for galho in cena.galhos:
        idade = t - galho.inicio
        if idade < 0:
            continue
        cor = galho.verde(giro)
        if idade < 0.42:
            cor = galho.geada(cor, idade)
        cena.folhas(tela, galho, cor)

    for luz in cena.espiral(giro):
        if t >= luz.inicio:
            fase = t * 4 + luz.fase
            pulso = (1 + sin(fase)) / 2
            brilho = 0.2 + pulso ** 3
            cena.pisca(tela, luz, brilho)

    for bola in cena.enfeites(giro):
        if t >= bola.inicio:
            cena.pendurar(tela, bola, t)

    if t > 10:
        brilho = 1 + 0.2 * sin(t * 4)
        cena.estrela(tela, t, brilho)

    cena.neve(tela, t, fundo=False)
    cena.editor(tela, t)
    return tela


if __name__ == "__main__":
    reproduzir(pinheiro, FPS, DURACAO)
