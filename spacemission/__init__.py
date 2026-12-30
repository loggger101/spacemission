# -*- coding: utf-8 -*-
"""spacemission: the best mission to each asteroid, and what it costs.

    >>> import spacemission.calc as calc
    >>> frame = calc.build_profitability_catalog(calc.CONFIG)

`__version__` counts releases of this package.  `calc.CalcConfig.
pipeline_version` is the model's own line, stamped into every row it writes,
and moves only when a release can move a number.

`ES_CORE_VERSION` is the release of the Rust engine this package uses, which has a
line of its own, and `ES_CORE_SOURCE` the fingerprint of the Rust it was built from:
a build of any other is not used.  rust/es_core/source_id.py writes both.

Importing the package imports no model: a worker, or an application that only
wants the version, should not pay for one.
"""

__version__ = "0.7.0"

ES_CORE_VERSION = "1.1.0"
ES_CORE_SOURCE = "394d69d609e8072b"
