from app.common.cache.cache_manager import (
    get_cache,
    set_cache,
    delete_cache,
    delete_cache_pattern
)


def test_cache_set_and_get():
    key = "test:cache:example"

    data = {
        "id": 1,
        "name": "Test User"
    }

    set_cache(key, data, ttl=60)

    assert get_cache(key) == data

    delete_cache(key)

    assert get_cache(key) is None


def test_cache_pattern_invalidation():
    set_cache("test:user:1:page:1", {"page": 1})
    set_cache("test:user:1:page:2", {"page": 2})
    set_cache("test:user:2:page:1", {"page": 1})

    delete_cache_pattern("test:user:1:*")

    assert get_cache("test:user:1:page:1") is None
    assert get_cache("test:user:1:page:2") is None
    assert get_cache("test:user:2:page:1") == {"page": 1}