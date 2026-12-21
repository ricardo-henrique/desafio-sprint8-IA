from backend.modules.anonymization import Pseudonymizer


def test_pseudonymizes_brazilian_identifiers_and_preserves_financial_value() -> None:
    pseudonymizer = Pseudonymizer(organization_id="org-1")
    original = (
        "João da Silva, CPF 123.456.789-00 e CNPJ 12.345.678/0001-90, "
        "email joao@example.com, telefone (11) 98765-4321, "
        "Rua das Flores 123, pagará R$ 5.000,00 à empresa XYZ."
    )

    result = pseudonymizer.pseudonymize(original)

    assert "123.456.789-00" not in result.text
    assert "12.345.678/0001-90" not in result.text
    assert "joao@example.com" not in result.text
    assert "98765-4321" not in result.text
    assert "Rua das Flores" not in result.text
    assert "R$ 5.000,00" in result.text
    assert "[CPF_001]" in result.text
    assert "[CNPJ_001]" in result.text
    assert len(result.mapping) >= 5


def test_reuses_placeholder_for_the_same_identifier() -> None:
    pseudonymizer = Pseudonymizer(organization_id="org-1")

    first = pseudonymizer.pseudonymize("Contato: joao@example.com")
    second = pseudonymizer.pseudonymize("Novo contato: joao@example.com")

    assert first.text.count("[EMAIL_001]") == 1
    assert second.text.count("[EMAIL_001]") == 1
