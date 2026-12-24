from math import radians
from espiral import Galaxia
from painel_galaxia import reproduzir

FPS = 60
DURACAO = 15
INCLINACAO = radians(51)
VELOCIDADE = radians(2.5)
espiral = Galaxia(DURACAO, INCLINACAO)


def galaxia(t):
    tela = espiral.ceu(t)
    giro = t * VELOCIDADE

    poeira, cor = espiral.bracos(giro)
    espiral.halo(tela, poeira, cor)
    espiral.ascii(tela, poeira, cor)
    espiral.nucleo(tela, t)
    espiral.estrelas(tela, giro, t)
    espiral.editor(tela, t)
    return tela


if __name__ == "__main__":
    reproduzir(galaxia, FPS, DURACAO)
