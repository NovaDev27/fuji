"""
fuji/exemplos.py — `fuji examples` e `fuji exemplos`: copiam os programas prontos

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
from .idiomas import t as _t

PASTA_PADRAO = "fuji-exemplos"
PASTA_EM_INGLES = "fuji-examples"


def _procurar(pasta: str, prova: str) -> Path | None:
    candidatas = []
    if getattr(sys, "frozen", False):
        candidatas.append(Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent)) / pasta)
        candidatas.append(Path(sys.executable).parent / pasta)
    candidatas.append(Path(__file__).resolve().parent.parent / pasta)
    return next((c for c in candidatas if (c / prova).exists()), None)


def pasta_dos_examples() -> Path | None:
    """`fuji examples`: os programas em inglês, do primeiro print ao serviço web."""
    return _procurar("examples", "01-hello.fj")


def pasta_das_trilhas() -> Path | None:
    """Onde estão as trilhas: dentro do pacote sem Python ou no código clonado."""
    return _procurar("trilhas", "robotica/exemplos")


def _caixa(*linhas, titulo=_t("ERRO FUJI")):
    print(f"╔══ {titulo} {'═' * max(3, 70 - len(titulo))}")
    for l in linhas:
        print(f"║  {l}")
    print("╚" + "═" * 74)


def copiar_exemplos(destino: str | None = None, em_ingles: bool = False) -> bool:
    """`fuji exemplos` copia as trilhas; `fuji examples`, os programas em inglês."""
    destino = destino or (PASTA_EM_INGLES if em_ingles else PASTA_PADRAO)
    origem = pasta_dos_examples() if em_ingles else pasta_das_trilhas()
    grupo = "examples" if em_ingles else "trilhas"
    if origem is None:
        _caixa(_t("Não achei os exemplos das trilhas nesta instalação da Fuji."),
               _t("Dica: baixe pelo GitHub, em https://github.com/NovaDev27/fuji/tree/master/trilhas"))
        return False

    raiz = Path(destino)
    if raiz.exists() and not raiz.is_dir():
        _caixa(_t("'{0}' já existe e é um arquivo, não uma pasta.", destino),
               _t("Dica: escolha outro nome:  fuji exemplos outra-pasta"))
        return False

    novos, mantidos = 0, 0
    for arq in sorted(origem.rglob("*")):
        if not arq.is_file() or "__pycache__" in arq.parts:
            continue
        alvo = raiz / grupo / arq.relative_to(origem)
        if alvo.exists():
            mantidos += 1
            continue
        alvo.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(arq, alvo)
        novos += 1

    print(_t("Exemplos das trilhas em: {0}", raiz.resolve()))
    if novos:
        print(_t("  {0} arquivo(s) copiado(s).", novos))
    if mantidos:
        print(_t("  {0} arquivo(s) já existia(m) e ficaram como estavam (nada foi apagado).", mantidos))
    print()
    print(_t("Agora entre na pasta e rode a missão 1 da Trilha Robótica:"))
    print(f"  cd {destino}")
    print("  fuji examples/01-hello.fj" if em_ingles else "  fuji trilhas/robotica/exemplos/ir-ao-alvo.fj")
    return True
