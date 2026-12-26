from bosque import Bosque
from folhas import Queda
from painel_sakura import reproduzir

FPS = 60
DURACAO = 15
bosque = Bosque(DURACAO)
folhas = Queda(bosque.cerejeira)


def sakura(t):
    tela = bosque.anoitecer(t)
    bosque.montanhas(tela)
    bosque.reflexos(tela, t)

    bosque.chao(tela)
    folhas.tapete(tela, t)

    vento = bosque.vento(t)
    bosque.cerejeira.galhos(tela, vento)
    bosque.cerejeira.flores(tela, vento)

    folhas.no_ar(tela, t)
    bosque.editor(tela, t)
    return tela


if __name__ == "__main__":
    reproduzir(sakura, FPS, DURACAO)
