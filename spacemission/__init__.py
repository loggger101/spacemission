# -*- coding: utf-8 -*-
"""spacemission: the best mission to each asteroid, and what it costs.

    >>> import spacemission.calc as calc
    >>> frame = calc.build_profitability_catalog(calc.CONFIG)

`__version__` counts releases of this package.  `calc.CalcConfig.
pipeline_version` is the model's own line, stamped into every row it writes,
and moves only when a release can move a number.

Importing the package imports no model: a worker, or an application that only
wants the version, should not pay for one.
"""

__version__ = "0.1.0"
