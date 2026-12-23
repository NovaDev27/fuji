"""import "arquivo.fj" as nome: um programa Fuji em mais de um arquivo."""
import subprocess
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent


def rodar(pasta, principal, *args, cwd=None, **arquivos):
    for nome, texto in {"principal": principal, **arquivos}.items():
        alvo = pasta / (nome.replace("__", "/") + ".fj")
        alvo.parent.mkdir(exist_ok=True)
        alvo.write_text(texto, encoding="utf-8")
    alvo = [str(pasta / "principal.fj")] if not args else list(args)
    r = subprocess.run([sys.executable, str(RAIZ / "main.py"), *alvo], capture_output=True,
                       encoding="utf-8", cwd=cwd or RAIZ, timeout=60)
    return r.stdout + r.stderr


def test_usa_funcao_constante_e_tipo_de_outro_arquivo(tmp_path):
    saida = rodar(tmp_path, '''
import "motor.fj" as motor
print(motor.LIMITE, motor.dobro(4 m))
let p = motor.criar("m1")
print(p.nome, motor.nome_de(p))
''', motor='''
import fuji.math as m
type Motor { nome: str }
let LIMITE = 3
fn dobro(x) { return m.abs(x) * 2 }
fn criar(n) { return Motor(n) }
fn nome_de(x: Motor) { return x.nome }
''')
    assert saida.split("\n")[:2] == ["3 8 m", "m1 m1"], saida


def test_valor_que_muda_dentro_do_arquivo_aparece_fora(tmp_path):
    saida = rodar(tmp_path, '''
import "conta.fj" as conta
conta.somar()
conta.somar()
print(conta.total)
''', conta='let total = 0\nfn somar() { total = total + 1 }\n')
    assert saida.strip() == "2"


def test_nomes_nao_se_misturam(tmp_path):
    saida = rodar(tmp_path, '''
let x = 1
import "outro.fj" as outro
fn mostrar() { return "de fora" }
print(x, outro.x, outro.usar())
''', outro='let x = 2\nfn mostrar() { return "de dentro" }\nfn usar() { return mostrar() }\n')
    assert saida.strip() == "1 2 de dentro"


def test_caminho_conta_da_pasta_de_quem_importa_e_roda_uma_vez(tmp_path):
    saida = rodar(tmp_path, '''
import "pecas/a.fj" as a
import "pecas/b.fj" as b
print(a.v, b.v)
''', cwd=tmp_path.parent, pecas__a='import "b.fj" as b\nlet v = b.v + 1\n', pecas__b='print("rodou b")\nlet v = 10\n')
    assert saida.split("\n")[:2] == ["rodou b", "11 10"], saida


def test_testes_do_importado_nao_rodam_junto(tmp_path):
    principal = 'import "lib.fj" as lib\ntest "usa a lib" { esperar(lib.f()).ser(1) }\n'
    saida = rodar(tmp_path, principal, lib='fn f() { return 1 }\ntest "da lib" { esperar(f()).ser(1) }\n')
    assert "usa a lib" in saida and "da lib" not in saida
    saida = rodar(tmp_path, principal, "--test", str(tmp_path))
    assert "2 suites, 2 casos, 0 falhas" in saida


@pytest.mark.parametrize("principal, lib, trechos", [
    ('import "lib.fj"', "", ["Falta dar um nome", 'import "lib.fj" as pecas']),
    ('import "lib.py" as l', "", ["não é um arquivo .fj"]),
    ('import "sumiu.fj" as l', "", ['Não achei o arquivo "sumiu.fj"', "Procurei em", "Linha 1"]),
    ('import "lib.fj" as l', "let x = (1 +", ['"lib.fj" tem um erro', "Linha 1"]),
    ('import "lib.fj" as l', "\nlet x = 1 m + 1 s", ["Linha 2 de lib.fj"]),
    ('import "lib.fj" as l\n\nl.f(0)', "fn f(x) {\n\n\n\n    return 1 / x\n}", ["Linha 5 de lib.fj"]),
    ('import "lib.fj" as l', 'import "principal.fj" as p', []),
    ('import "lib.fj" as l', 'import "lib.fj" as eu', ["em círculo"]),
    ('import "lib.fj" as l\nl.dobr(1)', "fn dobro(x) { return x }", ["dobro"]),
    ('import "lib.fj" as l\nl.print(1)', "let a = 1", ["print"]),
])
def test_erros_explicam(tmp_path, principal, lib, trechos):
    saida = rodar(tmp_path, principal, lib=lib)
    assert "ERRO FUJI" in saida
    assert "Traceback" not in saida and "ERRO INTERNO" not in saida
    for t in trechos:
        assert t in saida, saida


def test_simbolos_de_fora_nao_entram(tmp_path):
    """O arquivo importado não enxerga as variáveis de quem importa."""
    saida = rodar(tmp_path, 'let segredo = 1\nimport "lib.fj" as l\nl.f()', lib="fn f() { return segredo }")
    assert "segredo" in saida and "ERRO FUJI" in saida
