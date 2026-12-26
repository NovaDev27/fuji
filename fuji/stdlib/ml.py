"""
fuji/stdlib/ml.py: checks for machine learning pipelines, with Result

Functions:
    ml.check_fitted(estimator)         → Result<any, str>
    ml.check_data_shape(X, y)          → Result<any, str>
    ml.check_no_nan(X, name)           → Result<any, str>
    ml.check_scaler(scaler, X, name)   → Result<any, str>
    ml.check_n_clusters(k, n_samples)  → Result<int, str>

Each one returns Ok(value) if it is valid, or Err(a message that teaches) if not.

In Fuji:
    import fuji.ml
    let model = fuji.ml.check_fitted(knn)?
"""
import sys

from fuji.interpreter import FujiOk, FujiErr, NULL


def check_fitted(estimator) -> object:
    """Checks whether the sklearn estimator was trained (fit was called).
    Common mistake: calling predict() before calling fit().
    """
    if estimator is None:
        return FujiErr(
            ("Null model: you passed 'null' as the estimator.\n"
             "  Tip: train the model with .fit(X, y) before using it.")
        )
    try:
        import sklearn.utils.validation as skval
        skval.check_is_fitted(estimator)
        return FujiOk(estimator)
    except ImportError:
        return FujiErr("sklearn is not installed (pip install scikit-learn)")
    except (skval.NotFittedError, Exception) as e:
        if "not fitted" in str(e).lower() or "notfitted" in str(type(e).__name__).lower():
            return FujiErr(
                ("Model not trained: you are trying to predict before training.\n"
                 "  Tip: call model.fit(X_train, y_train) before model.predict(X_test).\n"
                 "  Example:\n"
                 "      let model = KNeighborsClassifier(n_neighbors = 5)\n"
                 "      model.fit(X_train, y_train)     # <-- essential\n"
                 "      let pred = model.predict(X_test) # only then")
            )
        return FujiErr(
            ("Error while checking the model: {0}\n"
             "  Tip: make sure the estimator is valid.").format(e)
        )


def check_data_shape(X, y) -> object:
    """Checks whether X and y have the same number of samples.
    Common mistake: passing X with N rows and y with M rows (N != M).
    """
    if X is None or y is None:
        return FujiErr(
            ("Null data: X or y can't be 'null'.\n"
             "  Tip: load the data before calling fit().")
        )
    try:
        n_x = X.shape[0] if hasattr(X, "shape") else len(X)
        n_y = y.shape[0] if hasattr(y, "shape") else len(y)
    except Exception as e:
        return FujiErr(
            ("Could not get the size of the data: {0}\n"
             "  Tip: X and y must be arrays or dataframes with .shape.").format(e)
        )
    if n_x == 0 or n_y == 0:
        return FujiErr(
            ("Empty set: X or y has 0 samples.\n"
             "  Tip: check if the dataset was loaded correctly.")
        )
    if n_x != n_y:
        return FujiErr(
            ("Sizes do not match: X has {0} samples, y has {1}.\n"
             "  Tip: each row of X must have a label in y.\n"
             "  Example: X.shape = (150, 4)  →  y.shape = (150,)").format(n_x, n_y)
        )
    return FujiOk((X, y))


def check_no_nan(X, name: str = "X") -> object:
    """Checks whether X has NaN or infinite values.
    Common mistake: training a model with data that has NaN.
    """
    if X is None:
        return FujiErr(
            ("Null data: '{0}' can't be 'null'.\n"
             "  Tip: fill missing values with df.fillna() before training.").format(name)
        )
    try:
        import numpy as np
        # pandas is optional: if X is a DataFrame, it was already imported
        pd = sys.modules.get("pandas")
        if pd is not None and isinstance(X, pd.DataFrame):
            # Picks only the numeric columns for the check
            numeric_cols = X.select_dtypes(include=[np.number]).columns.tolist()
            if len(numeric_cols) == 0:
                return FujiOk(X)
            arr = X[numeric_cols].values
        else:
            arr = X.values if hasattr(X, "values") else X
        if np.any(np.isnan(arr)):
            return FujiErr(
                ("NaN found in '{0}': the model does not accept missing values.\n"
                 "  Tip: use pandas.DataFrame.fillna() or sklearn.SimpleImputer.\n"
                 "  Example:\n"
                 "      let imputer = SimpleImputer(strategy = 'median')\n"
                 "      X_clean = imputer.fit_transform(X)").format(name)
            )
        if np.any(np.isinf(arr)):
            return FujiErr(
                ("Infinity found in '{0}': replace it with finite values.\n"
                 "  Tip: use np.nan_to_num(x, posinf=1e10, neginf=-1e10)").format(name)
            )
        return FujiOk(X)
    except ImportError:
        return FujiErr("numpy is not installed (pip install numpy)")
    except Exception as e:
        return FujiErr("Error while checking NaN in '{0}': {1}".format(name, e))


def check_scaler(scaler, X, name: str = "X") -> object:
    """Checks that the scaler will not divide by zero (constant feature).
    Common mistake: StandardScaler on a feature with standard deviation = 0.
    """
    if scaler is None:
        return FujiErr(
            ("Null scaler: you passed 'null' as the scaler.\n"
             "  Tip: create the scaler with 'let scaler = StandardScaler()' before using it.")
        )
    try:
        scaler.fit(X)
        import numpy as np
        var = scaler.var_
        if np.any(var <= 0):
            idxs = np.where(var <= 0)[0].tolist()
            return FujiErr(
                ("Division by zero in the scaling: feature(s) {0} have zero variance.\n"
                 "  Tip: remove constant features before scaling.\n"
                 "  Cause: StandardScaler divides by the standard deviation; if variance = 0, std "
                 "= 0.\n"
                 "  Solution: check if a column of the dataset has a single value.").format(idxs)
            )
        return FujiOk(scaler)
    except Exception as e:
        return FujiErr(
            ("Error while fitting the scaler: {0}\n"
             "  Tip: check if the data is numeric and has no NaN.").format(e)
        )


def check_n_clusters(k: int, n_samples: int) -> object:
    """Checks whether the number of clusters makes sense.
    Common mistake: KMeans with k > n_samples or k < 2.
    """
    if k is None or not isinstance(k, int):
        return FujiErr(
            ("The number of clusters (k) must be a whole number.\n"
             "  Tip: use 'KMeans(n_clusters = 3)'.")
        )
    if k < 2:
        return FujiErr(
            ("k = {0} is not valid: the number of clusters must be >= 2.\n"
             "  Tip: with k=1 there is no grouping: all points belong to the same group.").format(k)
        )
    if n_samples is None or not isinstance(n_samples, int):
        return FujiErr("The number of samples must be a whole number.")
    if k > n_samples:
        return FujiErr(
            ("k = {0} but there are only {1} samples.\n"
             "  Tip: the number of clusters (k) can't be larger than the number of samples.\n"
             "  Cause: KMeans needs at least 1 sample per cluster.").format(k, n_samples)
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
