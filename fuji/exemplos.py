"""
fuji/exemplos.py — `fuji exemplos`: copia as trilhas para a pasta do aluno

Quem instala pelo comando de uma linha recebe só o executável. As trilhas
(engenharia, robótica, criptografia, financeiro) mandam rodar `fuji trilhas/.../x.fj`, então
este comando cria `fuji-exemplos/trilhas/...` com os mesmos caminhos do
repositório: o mesmo comando da trilha funciona dentro de `fuji-exemplos` e no
código clonado do GitHub.

Nunca apaga nem sobrescreve: arquivo que já existe (e que o aluno pode ter
mudado) fica como está.
"""

import shutil
import sys
from pathlib import Path

PASTA_PADRAO = "fuji-exemplos"


def pasta_das_trilhas() -> Path | None:
    """Onde estão as trilhas: dentro do pacote sem Python ou no código clonado."""
    candidatas = []
    if getattr(sys, "frozen", False):
        candidatas.append(Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent)) / "trilhas")
        candidatas.append(Path(sys.executable).parent / "trilhas")
    candidatas.append(Path(__file__).resolve().parent.parent / "trilhas")
    for c in candidatas:
        if (c / "robotica" / "exemplos").is_dir():
            return c
    return None


def _caixa(*linhas, titulo="ERRO FUJI"):
    print(f"╔══ {titulo} {'═' * max(3, 70 - len(titulo))}")
    for l in linhas:
        print(f"║  {l}")
    print("╚" + "═" * 74)


def copiar_exemplos(destino: str = PASTA_PADRAO) -> bool:
    origem = pasta_das_trilhas()
    if origem is None:
        _caixa("Não achei os exemplos das trilhas nesta instalação da Fuji.",
               "Dica: baixe pelo GitHub, em https://github.com/NovaDev27/fuji/tree/master/trilhas")
        return False

    raiz = Path(destino)
    if raiz.exists() and not raiz.is_dir():
        _caixa(f"'{destino}' já existe e é um arquivo, não uma pasta.",
               "Dica: escolha outro nome:  fuji exemplos outra-pasta")
        return False

    novos, mantidos = 0, 0
    for arq in sorted(origem.rglob("*")):
        if not arq.is_file() or "__pycache__" in arq.parts:
            continue
        alvo = raiz / "trilhas" / arq.relative_to(origem)
        if alvo.exists():
            mantidos += 1
            continue
        alvo.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(arq, alvo)
        novos += 1

    print(f"Exemplos das trilhas em: {raiz.resolve()}")
    if novos:
        print(f"  {novos} arquivo(s) copiado(s).")
    if mantidos:
        print(f"  {mantidos} arquivo(s) já existia(m) e ficaram como estavam (nada foi apagado).")
    print()
    print("Agora entre na pasta e rode a missão 1 da Trilha Robótica:")
    print(f"  cd {destino}")
    print("  fuji trilhas/robotica/exemplos/ir-ao-alvo.fj")
    return True
