from oriental import Dragao
from cenario import Ceu
from painel_dragao import reproduzir

FPS = 60
DURACAO = 15
ceu = Ceu(DURACAO)
dragao = Dragao(DURACAO)


def voo(t):
    tela = ceu.anoitecer(t)
    ceu.nuvens_distantes(tela, t)

    postura = dragao.voar(t)
    dragao.garras(tela, postura, False)
    dragao.escamas(tela, postura, t)
    dragao.garras(tela, postura, True)
    dragao.cabeca(tela, postura, t)

    ceu.nevoa(tela, t)
    ceu.editor(tela, t)
    return tela


if __name__ == "__main__":
    reproduzir(voo, FPS, DURACAO)
