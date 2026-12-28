import pytest

from addons.associations_party_forum.models import PartyForumTopic
from addons.associations_party_forum.services import create_topic
from modules.associations.models import Association, AssociationType
from omni.vertical_testing import world


@pytest.fixture
def w(db):
    w = world("associations")
    w.party = Association.objects.create(
        entity=w.a,
        code="FORUM-PARTI",
        name="Parti forum",
        type=AssociationType.objects.get(entity=w.a, code="parti"),
        legal_form="party",
    )
    return w


@pytest.mark.django_db
def test_topic_is_linked_to_a_chat_channel(w):
    topic = create_topic(
        actor=w.manager,
        entity_id=w.a.pk,
        party=w.party,
        title="Programme municipal",
        body="Propositions pour la commune.",
    )
    assert PartyForumTopic.objects.filter(pk=topic.pk).exists()
    assert topic.channel.messages.count() == 1
