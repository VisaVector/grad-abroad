from django.core.management import call_command
from drf_spectacular.generators import SchemaGenerator

EXPECTED_PATHS = {
    "/api/v1/catalog/countries/",
    "/api/v1/catalog/migration-types/",
    "/api/v1/catalog/categories/",
    "/api/v1/catalog/fields-of-study/",
    "/api/v1/catalog/education-levels/",
    "/api/v1/guides/",
    "/api/v1/guides/{slug}/",
}
EXPECTED_GUIDE_PARAMS = {
    "q",
    "country",
    "migration_type",
    "category",
    "field_of_study",
    "education_level",
    "content_type",
    "ordering",
}


def _schema():
    return SchemaGenerator().get_schema(request=None, public=True)


def test_public_endpoints_are_documented():
    assert EXPECTED_PATHS <= set(_schema()["paths"])


def test_guide_list_documents_its_query_parameters():
    operation = _schema()["paths"]["/api/v1/guides/"]["get"]

    names = {parameter["name"] for parameter in operation["parameters"]}
    assert EXPECTED_GUIDE_PARAMS <= names


def test_schema_export_has_no_warnings(tmp_path):
    target = tmp_path / "openapi.yaml"

    call_command("spectacular", file=str(target), fail_on_warn=True)

    assert target.stat().st_size > 0