import textwrap

from xania_builder.lifetime import reinsert_hits
from xania_builder.source import Index

SRC = '''\
void raw_kill(Char *ch, Char *victim, int part) {
    extract_char(victim, true);
}
void extract_char(Char *ch, bool del) {
    char_from_room(ch);
}
void char_to_room(Char *ch, Room *room) {
    room->people.add(ch);
}
void hurt(Char *ch, Char *victim) {
    raw_kill(ch, victim, 0);
}
void blow_away(Char *ch, Char *who) {
    char_to_room(who, random_room());
}
bool damage(Char *ch, Char *victim, int dam) {
    if (victim->is_pos_dead())
        return false;
    if (victim->hit < 0)
        raw_kill(ch, victim, 0);
    blow_away(ch, victim);
    return true;
}
void tornado(Char *ch, Char *victim) {
    hurt(ch, victim);
    blow_away(ch, victim);
}
void tornado_caster(Char *ch, Char *victim) {
    hurt(ch, victim);
    blow_away(victim, ch);
}
void tornado_checked(Char *ch, Char *victim) {
    hurt(ch, victim);
    if (victim->in_room != nullptr)  // still alive: no return, so only the guard stops the search
        blow_away(ch, victim);
}
void bash_twice(Char *ch, Char *victim) {
    damage(ch, victim, 10);
    damage(ch, victim, 10);
}
void do_at(Char *ch, Room *location, std::string_view command) {
    auto *original = ch->in_room;
    char_to_room(ch, location);
    ch->mud_.interpreter().interpret(ch, command);
    char_to_room(ch, original);
}
'''


def _hits(tmp_path):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "a.cpp").write_text(textwrap.dedent(SRC), encoding="utf-8")
    ix = Index(tmp_path)
    return {fn.short: reinsert_hits(ix, fn) for fn in ix.functions}


def test_a_char_killed_through_a_helper_and_put_back_in_a_room_is_flagged(tmp_path):
    by = _hits(tmp_path)
    assert len(by["tornado"]) == 1
    what, rel, line = by["tornado"][0]
    assert "`victim`" in what and "`hurt()`" in what and "`blow_away()`" in what
    assert (rel, line) == ("src/a.cpp", 26)  # the blow_away() line


def test_the_killer_isnt_the_one_who_dies(tmp_path):
    # raw_kill(ch, victim): only victim dies, so moving the caster after hurt() is fine.
    assert _hits(tmp_path)["tornado_caster"] == []


def test_a_check_that_the_char_is_still_in_a_room_clears_it(tmp_path):
    assert _hits(tmp_path)["tornado_checked"] == []


def test_a_callee_that_returns_early_for_a_dead_char_doesnt_count(tmp_path):
    # damage() can kill victim and can move it, but returns at once if it's already dead.
    assert _hits(tmp_path)["bash_twice"] == []


def test_a_command_run_through_interpret_may_have_extracted_its_char(tmp_path):
    # mattgodbolt/xania#323: `at <room> quit` put the quitter back in its room.
    assert len(_hits(tmp_path)["do_at"]) == 1
