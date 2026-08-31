from praveen_agent.verification import verify


ATTESTED = {"LangGraph", "Clay", "Bland.ai", "Amoris AIOS", "Intel Echo", "Amazon", "Meta"}


def test_recognises_attested_multi_word_entity():
    r = verify("Praveen shipped Amoris AIOS on LangGraph.", ATTESTED)
    assert "Amoris AIOS" in r.attested
    assert "LangGraph" in r.attested
    assert not r.unverified


def test_flags_unattested_tool():
    r = verify("Praveen also built with Salesforce and Snowflake.", ATTESTED)
    assert "Salesforce" in r.unverified
    assert "Snowflake" in r.unverified


def test_confidence_worsens_on_unverified_entity():
    r = verify("Praveen used Foobar in production.", ATTESTED)
    r.merge_confidence(["VERIFIED"])
    # Unverified entity should push confidence off VERIFIED.
    assert r.confidence != "VERIFIED"


def test_stopwords_ignored():
    r = verify("He is a great AI GTM Engineer at Amoris.", ATTESTED)
    assert not r.unverified
