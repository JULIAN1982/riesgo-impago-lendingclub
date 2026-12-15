"""Preprocesamiento y modelo de PD para la aplicación web (proyecto LendingClub).

Replica, para una solicitud cruda, la misma secuencia del notebook:
conversión de tipos -> nulos -> winsorización -> variables nuevas -> grupos CHAID
-> One-Hot (pipeline_arboles_ohe) -> XGBoost -> calibración de Platt.
Todos los parámetros se aprendieron con el entrenamiento (2007-06 a 2014-12); aquí no se reajusta nada.
"""
import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, ClassifierMixin, TransformerMixin

PLAZO_MESES = 36

# Datos que recibe la aplicación (antes de cualquier tratamiento)
ENTRADAS_NUMERICAS = ['annual_inc', 'dti', 'inq_last_6mths', 'revol_bal', 'revol_util', 'total_acc',
                      'acc_open_past_24mths', 'bc_open_to_buy', 'bc_util', 'mo_sin_old_il_acct',
                      'mo_sin_rcnt_rev_tl_op', 'mo_sin_rcnt_tl', 'mort_acc', 'mths_since_recent_bc',
                      'mths_since_recent_inq', 'num_actv_rev_tl', 'num_tl_op_past_12m', 'percent_bc_gt_75',
                      'installment', 'fico_range_low', 'fico_range_high']
ENTRADAS_TEXTO = ['sub_grade', 'home_ownership', 'purpose']
ENTRADAS_OPCIONALES = ['loan_amnt', 'int_rate']   # solo para calcular la cuota cuando no llega installment
ENTRADAS = ENTRADAS_NUMERICAS + ENTRADAS_TEXTO + ENTRADAS_OPCIONALES


def calcular_cuota(monto, tasa_anual_pct, n=PLAZO_MESES):
    """Cuota fija mensual (sistema francés). tasa_anual_pct en porcentaje, p. ej. 11.5."""
    monto = np.asarray(monto, dtype=float)
    r = np.asarray(tasa_anual_pct, dtype=float) / 100 / 12
    with np.errstate(divide='ignore', invalid='ignore'):
        cuota = np.where(r > 0, monto * r / (1 - (1 + r) ** (-n)), monto / n)
    return cuota


def logit(p):
    p = np.clip(np.asarray(p, dtype=float), 1e-6, 1 - 1e-6)
    return np.log(p / (1 - p))


class PreparacionSolicitud(BaseEstimator, TransformerMixin):
    """Convierte solicitudes crudas en las columnas de entrada de pipeline_arboles_ohe.

    parametros: diccionario armado en el notebook con los JSON de nulos, atípicos,
    ingeniería de características y selección de variables. fit() no aprende nada:
    los parámetros ya vienen del entrenamiento.
    """

    def __init__(self, parametros):
        self.parametros = parametros

    def fit(self, X, y=None):
        self.ajustado_ = True
        return self

    def __sklearn_is_fitted__(self):
        return True

    def transform(self, X):
        p = self.parametros
        X = pd.DataFrame(X).copy()
        for col in ENTRADAS:
            if col not in X.columns:
                X[col] = np.nan

        # 1. Conversión de tipos: texto con porcentaje -> número
        for col in ['revol_util', 'int_rate']:
            if not pd.api.types.is_numeric_dtype(X[col]):
                X[col] = pd.to_numeric(X[col].astype(str).str.replace('%', '', regex=False).str.strip(), errors='coerce')
        for col in ENTRADAS_NUMERICAS + ENTRADAS_OPCIONALES:
            X[col] = pd.to_numeric(X[col], errors='coerce')

        # Cuota: si no llega, se calcula con monto y tasa (36 meses)
        sin_cuota = X['installment'].isna() & X['loan_amnt'].notna() & X['int_rate'].notna()
        if sin_cuota.any():
            X.loc[sin_cuota, 'installment'] = calcular_cuota(X.loc[sin_cuota, 'loan_amnt'], X.loc[sin_cuota, 'int_rate'])

        # 2. Nulos: indicadores de faltante y medianas del entrenamiento
        for col in p['indicadores_faltante']:
            X[f'{col}_missing'] = X[col].isna().astype('int8')
        X = X.fillna({c: v for c, v in p['medianas'].items() if c in X.columns})
        for col in ['home_ownership', 'purpose']:
            X[col] = X[col].fillna('Unknown')

        # 3. Winsorización con los límites P1-P99 del entrenamiento
        for col, lim in p['limites_winsorizacion'].items():
            if col in X.columns:
                X[col] = X[col].clip(lower=lim['inferior'], upper=lim['superior'])

        # 4. Variables nuevas
        ingreso = X['annual_inc'].where(X['annual_inc'] > 0)
        X['installment_to_income'] = X['installment'] / (ingreso / 12)
        X['revol_bal_to_income'] = X['revol_bal'] / ingreso
        for col in ['installment_to_income', 'revol_bal_to_income']:
            r = p['relaciones'][col]
            X[col] = X[col].fillna(r['mediana_imputacion']).clip(lower=r['limite_inferior'], upper=r['limite_superior'])
        X['fico_mean'] = (X['fico_range_low'] + X['fico_range_high']) / 2
        X['sub_grade_num'] = X['sub_grade'].astype('string').str.strip().str.upper().map(p['orden_subgrado']).astype(float)
        X['inq_last_6mths_gt0'] = (X['inq_last_6mths'] > 0).astype('int8')

        # 5. Grupos CHAID (categoría no vista -> grupo de OTRAS)
        for col, mapa in p['grupos_chaid'].items():
            X[f'{col}_CHAID'] = X[col].astype(str).map(mapa).fillna(mapa.get('OTRAS', 'G1'))

        return X[p['columnas_salida']]


class ModeloPDCalibrado(BaseEstimator, ClassifierMixin):
    """XGBoost entrenado + calibrador de Platt (regresión logística sobre el logit de la PD)."""

    def __init__(self, modelo, calibrador, columnas, nombre):
        self.modelo = modelo
        self.calibrador = calibrador
        self.columnas = columnas
        self.nombre = nombre

    def fit(self, X, y=None):
        raise NotImplementedError('El modelo ya viene entrenado y calibrado desde el notebook.')

    def __sklearn_is_fitted__(self):
        return True

    @property
    def classes_(self):
        return np.array([0, 1])

    def pd_sin_calibrar(self, X):
        return self.modelo.predict_proba(X[self.columnas])[:, 1]

    def predict_proba(self, X):
        pd_cal = self.calibrador.predict_proba(logit(self.pd_sin_calibrar(X)).reshape(-1, 1))[:, 1]
        return np.column_stack([1 - pd_cal, pd_cal])

    def predict(self, X):
        return (self.predict_proba(X)[:, 1] >= 0.5).astype(int)

    def contribuciones_shap(self, X):
        """SHAP nativo de XGBoost (escala logit, sin calibrar). Solo para la vista interna del analista."""
        import xgboost as xgb
        Xc = X[self.columnas]
        c = self.modelo.get_booster().predict(xgb.DMatrix(Xc), pred_contribs=True)
        return pd.DataFrame(c[:, :-1], columns=self.columnas, index=Xc.index), c[:, -1]
