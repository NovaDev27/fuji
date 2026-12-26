"""
fuji/stdlib/ml.py — Validacao para pipelines de Machine Learning com Result<T,E>

Funcoes:
    ml.check_fitted(estimador)         → Result<any, str>
    ml.check_data_shape(X, y)          → Result<any, str>
    ml.check_no_nan(X, nome)           → Result<any, str>
    ml.check_scaler(scaler, X, nome)   → Result<any, str>
    ml.check_n_clusters(k, n_amostras) → Result<int, str>

Cada funcao retorna Ok(valor) se valido, ou Err(mensagem pedagogica) se invalido.
Uso no Fuji:
    import fuji.ml
    let modelo = fuji.ml.check_fitted(knn)?
"""
import sys

from ..idiomas import t as _t
from fuji.interpreter import FujiOk, FujiErr, NULL


def check_fitted(estimador) -> object:
    """Verifica se o estimator sklearn foi treinado (fit chamado).
    
    Erro comum: chamar predict() sem antes chamar fit().
    """
    if estimador is None:
        return FujiErr(
            _t("Modelo nulo: voce passou 'null' como estimador.\n"
               "  Dica: treine o modelo com .fit(X, y) antes de usar.")
        )
    try:
        import sklearn.utils.validation as skval
        skval.check_is_fitted(estimador)
        return FujiOk(estimador)
    except ImportError:
        return FujiErr(_t("sklearn nao esta instalado (pip install scikit-learn)"))
    except (skval.NotFittedError, Exception) as e:
        if "not fitted" in str(e).lower() or "notfitted" in str(type(e).__name__).lower():
            return FujiErr(
                _t("Modelo nao treinado: voce esta tentando prever sem treinar antes.\n"
                   "  Dica: chame modelo.fit(X_treino, y_treino) antes de modelo.predict(X_teste).\n"
                   "  Exemplo:\n"
                   "      let modelo = KNeighborsClassifier(n_neighbors = 5)\n"
                   "      modelo.fit(X_treino, y_treino)     # <-- essencial\n"
                   "      let pred = modelo.predict(X_teste) # so entao")
            )
        return FujiErr(
            _t("Erro ao verificar modelo: {0}\n  Dica: certifique-se de que o estimador e valido.", e)
        )


def check_data_shape(X, y) -> object:
    """Verifica se X e y tem o mesmo numero de amostras.
    
    Erro comum: passar X com N linhas e y com M linhas (N != M).
    """
    if X is None or y is None:
        return FujiErr(
            _t("Dados nulos: X ou y nao podem ser 'null'.\n"
               "  Dica: carregue os dados antes de chamar fit().")
        )
    try:
        n_x = X.shape[0] if hasattr(X, "shape") else len(X)
        n_y = y.shape[0] if hasattr(y, "shape") else len(y)
    except Exception as e:
        return FujiErr(
            _t("Nao foi possivel obter a dimensao dos dados: {0}\n"
               "  Dica: X e y devem ser arrays ou dataframes com .shape.", e)
        )
    if n_x == 0 or n_y == 0:
        return FujiErr(
            _t("Conjunto vazio: X ou y tem 0 amostras.\n"
               "  Dica: verifique se o dataset foi carregado corretamente.")
        )
    if n_x != n_y:
        return FujiErr(
            _t("Incompatibilidade de dimensoes: X tem {0} amostras, y tem {1}.\n"
               "  Dica: cada linha de X deve corresponder a um rotulo em y.\n"
               "  Exemplo: X.shape = (150, 4)  →  y.shape = (150,)", n_x, n_y)
        )
    return FujiOk((X, y))


def check_no_nan(X, nome: str = "X") -> object:
    """Verifica se X contem valores NaN ou Infinito.
    
    Erro comum: treinar modelo com dados que contem NaN.
    """
    if X is None:
        return FujiErr(
            _t("Dados nulos: '{0}' nao pode ser 'null'.\n"
               "  Dica: preencha valores ausentes com df.fillna() antes de treinar.", nome)
        )
    try:
        import numpy as np
        # o pandas é opcional: se X é um DataFrame, ele já foi importado
        pd = sys.modules.get("pandas")
        if pd is not None and isinstance(X, pd.DataFrame):
            # Seleciona apenas colunas numericas para o check
            numeric_cols = X.select_dtypes(include=[np.number]).columns.tolist()
            if len(numeric_cols) == 0:
                return FujiOk(X)
            arr = X[numeric_cols].values
        else:
            arr = X.values if hasattr(X, "values") else X
        if np.any(np.isnan(arr)):
            return FujiErr(
                _t("NaN detectado em '{0}': o modelo nao aceita valores ausentes.\n"
                   "  Dica: use pandas.DataFrame.fillna() ou sklearn.SimpleImputer.\n"
                   "  Exemplo:\n"
                   "      let imputer = SimpleImputer(strategy = 'median')\n"
                   "      X_limpo = imputer.fit_transform(X)", nome)
            )
        if np.any(np.isinf(arr)):
            return FujiErr(
                _t("Infinito detectado em '{0}': substitua por valores finitos.\n"
                   "  Dica: use np.nan_to_num(x, posinf=1e10, neginf=-1e10)", nome)
            )
        return FujiOk(X)
    except ImportError:
        return FujiErr(_t("numpy nao instalado (pip install numpy)"))
    except Exception as e:
        return FujiErr(_t("Erro ao verificar NaN em '{0}': {1}", nome, e))


def check_scaler(scaler, X, nome: str = "X") -> object:
    """Verifica se o scaler nao vai dividir por zero (feature constante).
    
    Erro comum: StandardScaler em feature com desvio padrao = 0.
    """
    if scaler is None:
        return FujiErr(
            _t("Scaler nulo: voce passou 'null' como scaler.\n"
               "  Dica: crie o scaler com 'let scaler = StandardScaler()' antes de usar.")
        )
    try:
        scaler.fit(X)
        import numpy as np
        var = scaler.var_
        if np.any(var <= 0):
            idxs = np.where(var <= 0)[0].tolist()
            return FujiErr(
                _t("Divisao por zero na normalizacao: feature(s) {0} tem variancia zero.\n"
                   "  Dica: remova features constantes antes de normalizar.\n"
                   "  Causa: StandardScaler divide pelo desvio padrao; se variancia = 0, std = 0.\n"
                   "  Solucao: verifique se ha colunas com valor unico no dataset.", idxs)
            )
        return FujiOk(scaler)
    except Exception as e:
        return FujiErr(
            _t("Erro ao ajustar scaler: {0}\n"
               "  Dica: verifique se os dados sao numericos e nao contem NaN.", e)
        )


def check_n_clusters(k: int, n_amostras: int) -> object:
    """Verifica se o numero de clusters e viavel.
    
    Erro comum: KMeans com k > n_amostras ou k < 2.
    """
    if k is None or not isinstance(k, int):
        return FujiErr(
            _t("Numero de clusters (k) deve ser um inteiro.\n  Dica: use 'KMeans(n_clusters = 3)'.")
        )
    if k < 2:
        return FujiErr(
            _t("k = {0} invalido: o numero de clusters deve ser >= 2.\n"
               "  Dica: com k=1 nao ha agrupamento — todos os pontos pertencem ao mesmo grupo.", k)
        )
    if n_amostras is None or not isinstance(n_amostras, int):
        return FujiErr(_t("Numero de amostras deve ser um inteiro."))
    if k > n_amostras:
        return FujiErr(
            _t("k = {0} mas ha apenas {1} amostras.\n"
               "  Dica: o numero de clusters (k) nao pode exceder o numero de amostras.\n"
               "  Causa: KMeans precisa de pelo menos 1 amostra por cluster.", k, n_amostras)
        )
    return FujiOk(k)


def _ok(value=None):
    if value is None:
        return FujiOk(NULL)
    return FujiOk(value)


def _err(msg: str):
    return FujiErr(str(msg))


MODULE = {
    "check_fitted": check_fitted,
    "check_data_shape": check_data_shape,
    "check_no_nan": check_no_nan,
    "check_scaler": check_scaler,
    "check_n_clusters": check_n_clusters,
}
