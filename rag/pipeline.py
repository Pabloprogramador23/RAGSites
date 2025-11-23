# path: rag/pipeline.py
"""Registro e carregamento dinâmico de pipelines legados."""

from importlib import import_module


PIPELINE_PATHS = {
    "Estado CE": "rag.pipeline_estadoce.PipelineEstadoCe",
    "Otimista": "rag.pipeline_otimista.PipelineOtimista",
    "O Povo": "rag.pipeline_povo.PipelinePovo",
    "ASCOM Fortaleza": "rag.pipeline_ascom_fortaleza.PipelineAscomFortaleza",
    "Blog do Eliomar": "rag.pipeline_blog_eliomar.PipelineBlogEliomar",
    "iBandCE": "rag.pipeline_ibandce.PipelineIbandCe",
    "Opinião CE": "rag.pipeline_opiniaoce.PipelineOpiniaoCe",
}


def _import_pipeline(dotted_path: str):
    module_path, class_name = dotted_path.rsplit(".", 1)
    module = import_module(module_path)
    return getattr(module, class_name)


def get_pipelines():
    """Retorna instâncias de todos os pipelines registrados."""
    pipelines = {}
    for name, dotted_path in PIPELINE_PATHS.items():
        cls = _import_pipeline(dotted_path)
        pipelines[name] = cls()
    return pipelines
