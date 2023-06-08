from typing import Any


def filter_none(data: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in data.items() if value is not None}


def has_key(key: str, data: dict[str, Any]) -> bool:
    return key in data


def has_keys(keys: list[str], data: dict[str, Any]) -> bool:
    return all(key in data for key in keys)


def has_keys_none(keys: list[str], data: dict[str, Any]) -> bool:
    return all(key in data for key in keys)


def get_value(key: str, data: dict[str, Any]) -> Any:
    return data.get(key)


def rename_key(old_name: str, new_name: str, data: dict[str, Any]) -> dict[str, Any]:
    if has_key(old_name, data):
        data[new_name] = data.pop(old_name)
    return data


def remove_keys(keys: list[str], data: dict[str, Any]) -> list[Any]:
    return [data.pop(key) for key in keys if key in data]


def snake_case_mapping(elements: dict[str, Any]) -> dict[str, Any]:
    return {key: '_'.join(key.lower().split()) for key in elements}


def switch_key_value(items: dict[str, Any]):
    return {y: x for x, y in items.items()}


def filter_duplicates(lst: list[dict[str, Any]], keys: list[str] = None):
    """
    Filters duplicates from a list of dictionaries based on the specified keys.

    Args:
        lst (list[dict[str, Any]]): A list of dictionaries to filter.
        keys (list[str], optional): A list of keys to use when checking for duplicates. If None,
            all keys in the dictionaries will be used. Defaults to None.

    Returns:
        list[dict[str, Any]]: A new list of dictionaries with duplicates removed.
    """
    unique_tuples = set()
    unique_dicts = []
    for dict_data in lst:
        if keys is None:
            tuple_data = tuple(dict_data.items())
        else:
            tuple_data = tuple((key, dict_data.get(key)) for key in keys)
        if tuple_data not in unique_tuples:
            unique_tuples.add(tuple_data)
            unique_dicts.append(dict_data.copy())
    return unique_dicts
