from carpa import Carpa
from lago import Lago
from painel_koi import reproduzir

FPS = 60
DURACAO = 15
lago = Lago(DURACAO)
koi = Carpa(DURACAO)


def carpa_koi(t):
    tela = lago.agua(t)
    postura = koi.nadar(t)

    lago.ondas(tela, t)
    koi.rastro(tela, t)
    koi.sombra(tela, postura)

    koi.nadadeiras(tela, postura, t)
    koi.escamas(tela, postura, t)
    koi.rosto(tela, postura)
    lago.margens(tela, t)
    lago.editor(tela, t)
    return tela


if __name__ == "__main__":
    reproduzir(carpa_koi, FPS, DURACAO)
