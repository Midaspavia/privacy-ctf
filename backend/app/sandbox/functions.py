"""The SQL functions the player may call. Everything else is refused.

Missing one for a new challenge? The error says "no such function: name". Add the name below, or
pass extra_functions=... to Sandbox (or `functions` in a Rule) for one challenge only.

Left out on purpose: load_extension, fts3_tokenizer, randomblob, zeroblob and the like.
"""

ALLOWED_FUNCTIONS = frozenset(
    """
    abs avg cast ceil ceiling char coalesce concat concat_ws count cume_dist date datetime
    dense_rank exp first_value floor format glob group_concat hex ifnull iif instr julianday
    lag last_value lead length like likelihood likely ln log log10 log2 lower ltrim max min mod
    nth_value ntile nullif octet_length percent_rank pi pow power printf quote random rank
    replace round row_number rtrim sign sqrt string_agg strftime substr substring sum time
    timediff total trim trunc typeof unhex unicode unixepoch unlikely upper
    """.split()
)
