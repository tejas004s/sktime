import sys
import types
from unittest.mock import patch

import pytest

from sktime.base import BaseObject
from sktime.forecasting.naive import NaiveForecaster
from sktime.utils._estimator_html_repr import _HTMLDocumentationLinkMixin


@pytest.mark.parametrize("mock_version", ["0.3.0.dev0", "0.12.0"])
def test_doc_link_generator(mock_version):
    """Test `_generate_doc_link` for generating sktime documentation links."""
    with patch("sktime.__version__", mock_version):
        expected_version = mock_version.split(".dev")[0]
        expected_path = "sktime.utils._HTMLDocumentationLinkMixin"
        expected_url = (
            f"https://www.sktime.net/en/v{expected_version}/api_reference/auto_generated/"
            f"{expected_path}.html"
        )
        assert _HTMLDocumentationLinkMixin()._generate_doc_link() == expected_url


def test_get_doc_link():
    """Test `_get_doc_link` for native sktime objects."""
    with patch("sktime.__version__", "0.12.0"):
        expected_url = (
            "https://www.sktime.net/en/v0.12.0/api_reference/auto_generated/"
            "sktime.utils._HTMLDocumentationLinkMixin.html"
        )
        assert _HTMLDocumentationLinkMixin()._get_doc_link() == expected_url

        est = NaiveForecaster()
        assert est.get_tag("source_pkg") == "sktime"
        assert est.get_tag("source_pkg_version") == "0.12.0"
        assert est._get_doc_link() == (
            "https://www.sktime.net/en/v0.12.0/api_reference/auto_generated/"
            "sktime.forecasting.naive.NaiveForecaster.html"
        )


def test_get_doc_link_external_default_empty():
    """External BaseObject without custom doc link should return empty string."""
    ExternalEstimator = type(
        "ExternalEstimator",
        (BaseObject,),
        {"__module__": "external_pkg.models"},
    )
    est = ExternalEstimator()
    assert est.get_tag("source_pkg") == "external_pkg"
    assert est.get_tag("source_pkg_version") is None
    assert est._get_doc_link() == ""
    assert "sktime.net" not in est._repr_html_()


def test_get_doc_link_custom_generate_override():
    """Subclasses can override `_generate_doc_link` for private/3rd-party packages."""
    fake_mod = types.ModuleType("private_pkg")
    fake_mod.__version__ = "1.4.2"

    def _custom_doc_link(self):
        version = self.get_tag("source_pkg_version")
        return f"https://docs.internal.example/v{version}/{self.__class__.__name__}"

    CustomEstimator = type(
        "CustomEstimator",
        (BaseObject,),
        {
            "__module__": "private_pkg.estimators",
            "_generate_doc_link": _custom_doc_link,
        },
    )

    with patch.dict(sys.modules, {"private_pkg": fake_mod}):
        est = CustomEstimator()
        expected = "https://docs.internal.example/v1.4.2/CustomEstimator"
        assert est.get_tag("source_pkg") == "private_pkg"
        assert est.get_tag("source_pkg_version") == "1.4.2"
        assert est._get_doc_link() == expected
        assert expected in est._repr_html_()


def test_get_doc_link_custom_template_override():
    """2nd/3rd-party base classes can override `_doc_link_module` and template."""
    fake_mod = types.ModuleType("third_party_pkg")
    fake_mod.__version__ = "2.5.1.dev0"

    ThirdPartyBase = type(
        "ThirdPartyBase",
        (BaseObject,),
        {
            "__module__": "third_party_pkg.base",
            "_doc_link_module": "third_party_pkg",
            "_doc_link_template": "https://thirdparty.example/v{version}/api/{path}.html",
        },
    )
    ThirdPartyModel = type(
        "ThirdPartyModel",
        (ThirdPartyBase,),
        {"__module__": "third_party_pkg._internal.model"},
    )

    with patch.dict(sys.modules, {"third_party_pkg": fake_mod}):
        est = ThirdPartyModel()
        assert est.get_tag("source_pkg") == "third_party_pkg"
        assert est.get_tag("source_pkg_version") == "2.5.1.dev0"
        assert (
            est._get_doc_link()
            == "https://thirdparty.example/v2.5.1/api/third_party_pkg.ThirdPartyModel.html"
        )


def test_source_pkg_explicit_tags_preserved():
    """Explicitly set `source_pkg` / `source_pkg_version` class tags are preserved."""

    class ExplicitPkgObject(BaseObject):
        _tags = {
            "source_pkg": "explicit_pkg",
            "source_pkg_version": "9.8.7",
        }

    obj = ExplicitPkgObject()
    assert obj.get_tag("source_pkg") == "explicit_pkg"
    assert obj.get_tag("source_pkg_version") == "9.8.7"
