from math import pi, sin
from ceunoite import Noite, reproduzir

FPS = 60
DURACAO = 15
TEMPO_DA_CENA = 20
noite = Noite()


def voo(t):
    t *= TEMPO_DA_CENA / DURACAO
    tela = noite.ceu(t)
    noite.lua(tela, t)
    noite.montanhas(tela, t)
    noite.vila(tela, t)

    fase = t * pi
    salto = 1.6 * sin(fase / 2)
    x = noite.distancia(t)
    y = 33 + salto
    passo = fase * 1.82

    noite.rastro(tela, t)
    noite.presentes(tela, t)
    noite.fogos(tela, t)

    noite.passagem(tela, x, y, t)
    noite.rena(tela, x, y, passo, t)
    noite.redeas(tela, x, y, t)
    noite.treno(tela, x, y, t)
    noite.noel(tela, x, y)

    noite.neve(tela, t)
    noite.saudacao(tela, t)
    noite.editor(tela, t)
    return tela


if __name__ == "__main__":
    reproduzir(voo, FPS, DURACAO)
