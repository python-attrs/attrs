# SPDX-License-Identifier: MIT


from ._compat import get_generic_base
from ._make import _OBJ_SETATTR, NOTHING, fields
from .exceptions import AttrsAttributeNotFoundError


_ATOMIC_TYPES = frozenset(
    {
        type(None),
        bool,
        int,
        float,
        str,
        complex,
        bytes,
        type(...),
        type,
        range,
        property,
    }
)


def asdict(
    inst,
    recurse=True,
    filter=None,
    dict_factory=dict,
    retain_collection_types=False,
    value_serializer=None,
):
    """
    Like `attrs.asdict`, with two extra options.

    Args:
        dict_factory (~typing.Callable):
            A callable that creates each dictionary, such as
            `collections.OrderedDict`. The default is `dict`.

        retain_collection_types (bool):
            Set to `True` to keep collection types during recursion, as
            `attrs.asdict` does. By default, lists, tuples, sets, and
            frozensets become plain lists, except for dictionary keys.

    ..  versionadded:: 16.0.0 *dict_factory*
    ..  versionadded:: 16.1.0 *retain_collection_types*
    ..  versionadded:: 20.3.0 *value_serializer*
    ..  versionadded:: 21.3.0
        If *retain_collection_types* is `False`, collections used as dictionary
        keys become tuples.
    """
    cls = inst.__class__
    # Fast path for the common case: `fields()` is only needed for its error
    # handling and for specialized generics.
    attrs = getattr(cls, "__attrs_attrs__", None)
    if attrs is None:
        attrs = fields(cls)

    rv = dict_factory()
    for a in attrs:
        name = a.name
        v = getattr(inst, name)
        if filter is not None and not filter(a, v):
            continue

        if value_serializer is not None:
            v = value_serializer(inst, a, v)

        if recurse is True:
            value_type = type(v)
            if value_type in _ATOMIC_TYPES:
                rv[name] = v
            elif getattr(v.__class__, "__attrs_attrs__", None) is not None:
                rv[name] = asdict(
                    v,
                    True,
                    filter,
                    dict_factory,
                    retain_collection_types,
                    value_serializer,
                )
            elif issubclass(value_type, (tuple, list, set, frozenset)):
                cf = value_type if retain_collection_types is True else list
                items = [
                    (
                        i
                        if value_serializer is None
                        and type(i) in _ATOMIC_TYPES
                        else _asdict_anything(
                            i,
                            False,
                            filter,
                            dict_factory,
                            retain_collection_types,
                            value_serializer,
                        )
                    )
                    for i in v
                ]
                try:
                    rv[name] = cf(items)
                except TypeError:
                    if not issubclass(cf, tuple):
                        raise
                    # Workaround for TypeError: cf.__new__() missing 1 required
                    # positional argument (which appears, for a namedturle)
                    rv[name] = cf(*items)
            elif issubclass(value_type, dict):
                rv[name] = _asdict_dict(
                    v,
                    filter,
                    dict_factory,
                    retain_collection_types,
                    value_serializer,
                )
            else:
                rv[name] = v
        else:
            rv[name] = v
    return rv


def _asdict_anything(
    val,
    is_key,
    filter,
    dict_factory,
    retain_collection_types,
    value_serializer,
):
    """
    ``asdict`` only works on attrs instances; this works on anything.
    """
    val_type = type(val)
    if val_type in _ATOMIC_TYPES:
        rv = val
        if value_serializer is not None:
            rv = value_serializer(None, None, rv)
    elif getattr(val.__class__, "__attrs_attrs__", None) is not None:
        # Attrs class.
        rv = asdict(
            val,
            True,
            filter,
            dict_factory,
            retain_collection_types,
            value_serializer,
        )
    elif issubclass(val_type, (tuple, list, set, frozenset)):
        if retain_collection_types is True:
            cf = val.__class__
        elif is_key:
            cf = tuple
        else:
            cf = list

        rv = cf(
            [
                (
                    i
                    if value_serializer is None and type(i) in _ATOMIC_TYPES
                    else _asdict_anything(
                        i,
                        False,
                        filter,
                        dict_factory,
                        retain_collection_types,
                        value_serializer,
                    )
                )
                for i in val
            ]
        )
    elif issubclass(val_type, dict):
        rv = _asdict_dict(
            val,
            filter,
            dict_factory,
            retain_collection_types,
            value_serializer,
        )
    else:
        rv = val
        if value_serializer is not None:
            rv = value_serializer(None, None, rv)

    return rv


def _asdict_dict(mapping, filter, dict_factory, retain, value_serializer):
    """
    Convert dictionary keys and values for `asdict`.
    """
    if dict_factory is dict:
        # Build the dictionary directly to avoid a temporary list of pairs.
        return {
            (
                key
                if value_serializer is None and type(key) in _ATOMIC_TYPES
                else _asdict_anything(
                    key, True, filter, dict_factory, retain, value_serializer
                )
            ): (
                val
                if value_serializer is None and type(val) in _ATOMIC_TYPES
                else _asdict_anything(
                    val, False, filter, dict_factory, retain, value_serializer
                )
            )
            for key, val in mapping.items()
        }

    return dict_factory(
        [
            (
                _asdict_anything(
                    key, True, filter, dict_factory, retain, value_serializer
                ),
                _asdict_anything(
                    val, False, filter, dict_factory, retain, value_serializer
                ),
            )
            for key, val in mapping.items()
        ]
    )


def astuple(
    inst,
    recurse=True,
    filter=None,
    tuple_factory=tuple,
    retain_collection_types=False,
):
    """
    Like `attrs.astuple`, with two extra options.

    Args:
        tuple_factory (~typing.Callable):
            A callable that builds the result from a list of attribute values.
            The default is `tuple`. Pass `list` to return a list.

        retain_collection_types (bool):
            Set to `True` to keep collection types during recursion, as
            `attrs.astuple` does. By default, lists, tuples, sets, and
            frozensets become plain lists. Dictionary subclasses become
            plain dictionaries.

    ..  versionadded:: 16.2.0
    """
    cls = inst.__class__
    # Fast path for the common case: `fields()` is only needed for its error
    # handling and for specialized generics.
    attrs = getattr(cls, "__attrs_attrs__", None)
    if attrs is None:
        attrs = fields(cls)

    rv = []
    append = rv.append
    retain = retain_collection_types  # Very long. :/
    for a in attrs:
        v = getattr(inst, a.name)
        if filter is not None and not filter(a, v):
            continue
        value_type = type(v)
        if recurse is True:
            if value_type in _ATOMIC_TYPES:
                append(v)
            elif getattr(v.__class__, "__attrs_attrs__", None) is not None:
                append(astuple(v, True, filter, tuple_factory, retain))
            elif issubclass(value_type, (tuple, list, set, frozenset)):
                cf = v.__class__ if retain is True else list
                items = [
                    (
                        astuple(j, True, filter, tuple_factory, retain)
                        if type(j) not in _ATOMIC_TYPES
                        and getattr(j.__class__, "__attrs_attrs__", None)
                        is not None
                        else j
                    )
                    for j in v
                ]
                try:
                    append(cf(items))
                except TypeError:
                    if not issubclass(cf, tuple):
                        raise
                    # Workaround for TypeError: cf.__new__() missing 1 required
                    # positional argument (which appears, for a namedturle)
                    append(cf(*items))
            elif issubclass(value_type, dict):
                df = value_type if retain is True else dict
                append(
                    df(
                        [
                            (
                                (
                                    astuple(
                                        kk,
                                        filter=filter,
                                        tuple_factory=tuple_factory,
                                        retain_collection_types=retain,
                                    )
                                    if type(kk) not in _ATOMIC_TYPES
                                    and getattr(
                                        kk.__class__, "__attrs_attrs__", None
                                    )
                                    is not None
                                    else kk
                                ),
                                (
                                    astuple(
                                        vv,
                                        filter=filter,
                                        tuple_factory=tuple_factory,
                                        retain_collection_types=retain,
                                    )
                                    if type(vv) not in _ATOMIC_TYPES
                                    and getattr(
                                        vv.__class__, "__attrs_attrs__", None
                                    )
                                    is not None
                                    else vv
                                ),
                            )
                            for kk, vv in v.items()
                        ]
                    )
                )
            else:
                append(v)
        else:
            append(v)

    return rv if tuple_factory is list else tuple_factory(rv)


def has(cls):
    """
    Check whether *cls* is a class with *attrs* attributes.

    Args:
        cls (type): Class to introspect.

    Raises:
        TypeError: If *cls* is not a class.

    Returns:
        bool:
    """
    attrs = getattr(cls, "__attrs_attrs__", None)
    if attrs is not None:
        return True

    # No attrs, maybe it's a specialized generic (A[str])?
    generic_base = get_generic_base(cls)
    if generic_base is not None:
        generic_attrs = getattr(generic_base, "__attrs_attrs__", None)
        if generic_attrs is not None:
            # Stick it on here for speed next time.
            cls.__attrs_attrs__ = generic_attrs
        return generic_attrs is not None
    return False


def fields_equal(inst, other):
    """
    Compare *inst* and *other* field by field, **ignoring their classes**.

    Every field of *inst*'s class that takes part in equality (that is, it
    wasn't defined with ``eq=False``) is compared to the attribute of the same
    name on *other*, applying the field's *eq_key* (as set using
    ``field(eq=...)``) on both sides -- exactly like the ``__eq__`` that
    *attrs* generates, minus the check that both instances share a class.

    Only the fields of *inst* are considered, so if *other* has additional
    attributes, they're ignored. If *other* lacks one of *inst*'s fields, the
    result is `False`.

    This is useful to implement a custom ``__eq__`` that allows instances of
    *different* classes -- for instance a mutable and a frozen version of the
    same data -- to compare equal.

    .. note::
       If you write your own ``__eq__``, Python sets ``__hash__`` to `None`
       unless you also define it.  Pass ``unsafe_hash=True`` (or write a
       ``__hash__``) if your -- for example frozen -- class must stay hashable,
       and make sure that objects that compare equal also hash equal.

    Args:
        inst: Instance of a class with *attrs* attributes.

        other: Any object. It does not need to be an *attrs* instance.

    Raises:
        attrs.exceptions.NotAnAttrsClassError:
            If *inst*'s class is not an *attrs* class.

    Returns:
        bool: Whether all compared fields are equal.

    .. versionadded:: 26.2.0
    """
    for a in fields(inst.__class__):
        if not a.eq:
            continue

        other_value = getattr(other, a.name, _MISSING)
        if other_value is _MISSING:
            return False

        self_value = getattr(inst, a.name)
        if a.eq_key is not None:
            self_value = a.eq_key(self_value)
            other_value = a.eq_key(other_value)

        # Use == (not !=) to match the semantics of the generated __eq__.
        if self_value == other_value:
            continue

        return False

    return True


_MISSING = object()


def assoc(inst, **changes):
    """
    Copy *inst* and apply *changes*.

    This is different from `evolve` that applies the changes to the arguments
    that create the new instance.

    `evolve`'s behavior is preferable, but there are `edge cases`_ where it
    doesn't work. Therefore `assoc` is deprecated, but will not be removed.

    .. _`edge cases`: https://github.com/python-attrs/attrs/issues/251

    Args:
        inst: Instance of a class with *attrs* attributes.

        changes: Keyword changes in the new copy.

    Returns:
        A copy of inst with *changes* incorporated.

    Raises:
        attrs.exceptions.AttrsAttributeNotFoundError:
            If *attr_name* couldn't be found on *cls*.

        attrs.exceptions.NotAnAttrsClassError:
            If *cls* is not an *attrs* class.

    ..  deprecated:: 17.1.0
        Use `attrs.evolve` instead if you can. This function will not be
        removed due to the slightly different approach compared to
        `attrs.evolve`, though.
    """
    import copy

    new = copy.copy(inst)
    attrs = fields(inst.__class__)
    for k, v in changes.items():
        a = getattr(attrs, k, NOTHING)
        if a is NOTHING:
            msg = f"{k} is not an attrs attribute on {new.__class__}."
            raise AttrsAttributeNotFoundError(msg)
        _OBJ_SETATTR(new, k, v)
    return new


def resolve_types(
    cls, globalns=None, localns=None, attribs=None, include_extras=True
):
    """
    Resolve any strings and forward annotations in type annotations.

    This is only required if you need concrete types in :class:`Attribute`'s
    *type* field. In other words, you don't need to resolve your types if you
    only use them for static type checking.

    With no arguments, names will be looked up in the module in which the class
    was created. If this is not what you want, for example, if the name only
    exists inside a method, you may pass *globalns* or *localns* to specify
    other dictionaries in which to look up these names. See the docs of
    `typing.get_type_hints` for more details.

    Args:
        cls (type): Class to resolve.

        globalns (dict | None): Dictionary containing global variables.

        localns (dict | None): Dictionary containing local variables.

        attribs (list | None):
            List of attribs for the given class. This is necessary when calling
            from inside a ``field_transformer`` since *cls* is not an *attrs*
            class yet.

        include_extras (bool):
            Resolve more accurately by passing ``include_extras=True`` to
            `typing.get_type_hints`.

    Raises:
        TypeError: If *cls* is not a class.

        attrs.exceptions.NotAnAttrsClassError:
            If *cls* is not an *attrs* class and you didn't pass any attribs.

        NameError: If types cannot be resolved because of missing variables.

    Returns:
        *cls* so you can use this function also as a class decorator. Please
        note that you have to apply it **after** `attrs.define`. That means the
        decorator has to come in the line **before** `attrs.define`.

    ..  versionadded:: 20.1.0
    ..  versionadded:: 21.1.0 *attribs*
    ..  versionadded:: 23.1.0 *include_extras*
    """
    # Since calling get_type_hints is expensive we cache whether we've
    # done it already.
    if getattr(cls, "__attrs_types_resolved__", None) != cls:
        import typing

        kwargs = {
            "globalns": globalns,
            "localns": localns,
            "include_extras": include_extras,
        }

        hints = typing.get_type_hints(cls, **kwargs)
        for field in fields(cls) if attribs is None else attribs:
            if field.name in hints:
                # Since fields have been frozen we must work around it.
                _OBJ_SETATTR(field, "type", hints[field.name])
        # We store the class we resolved so that subclasses know they haven't
        # been resolved.
        cls.__attrs_types_resolved__ = cls

    # Return the class so you can use it as a decorator too.
    return cls
