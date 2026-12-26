from oceano import Oceano
from painel_aguas_vivas import reproduzir

FPS = 60
DURACAO = 15
mar = Oceano(DURACAO)


def aguas_vivas(t):
    tela = mar.fundo(t)

    cardume = mar.pulsar(t)
    mar.bioluminescencia(tela, cardume)
    mar.desenhar_ascii(tela, cardume)

    mar.plancton(tela, t)
    mar.editor(tela, t)
    return tela


if __name__ == "__main__":
    reproduzir(aguas_vivas, FPS, DURACAO)
