"""Os testes antigos conferem as mensagens em português; test_ingles.py, em inglês.

O idioma é escolhido quando a Fuji carrega, então vale para o processo todo (e
para os programas que os testes abrem).
"""

import os

os.environ["FUJI_LANG"] = "pt"
