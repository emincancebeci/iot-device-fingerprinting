from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import LabelEncoder
from sklearn.utils.class_weight import compute_sample_weight


def make_estimator(config, labels):
    kind = config.get("model_type", "random_forest")
    if kind == "random_forest":
        return RandomForestClassifier(**config["random_forest"]), labels, None, None
    if kind == "xgboost":
        from xgboost import XGBClassifier

        encoder = LabelEncoder().fit(labels)
        return (XGBClassifier(**config["xgboost"]), encoder.transform(labels),
                compute_sample_weight("balanced", labels), encoder)
    raise ValueError(f"Unsupported model type: {kind}")


def predict_labels(model, matrix, encoder=None):
    predictions = model.predict(matrix)
    return encoder.inverse_transform(predictions.astype(int)) if encoder is not None else predictions
