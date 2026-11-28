#!/usr/bin/env Rscript
# Generate rfmkit parity fixtures from R rfm 0.5.1 (commit 18f27e5).
#
# Usage (from the rfmkit repository root):
#   R_LIBS=.b1-tmp/rlib Rscript tools/rfmkit-fixtures.R --out tests/fixtures/rfmkit
#
# The script writes only deterministic content: no timestamps and no absolute
# paths.  Running it twice produces byte-identical files.

suppressPackageStartupMessages({
  library(rfm)
  library(jsonlite)
  library(tools)
})

args <- commandArgs(trailingOnly = TRUE)
out_arg <- NULL
i <- 1
while (i <= length(args)) {
  if (args[[i]] == "--out" && i < length(args)) {
    out_arg <- args[[i + 1]]
    i <- i + 2
  } else if (args[[i]] == "--allow-version") {
    i <- i + 1
  } else {
    stop("unknown argument: ", args[[i]])
  }
}
if (is.null(out_arg)) stop("usage: rfmkit-fixtures.R --out <dir>")
OUT <- normalizePath(out_arg, mustWork = FALSE)

if (as.character(packageVersion("rfm")) != "0.5.1") {
  stop("rfm must be 0.5.1; found ", as.character(packageVersion("rfm")))
}
if (packageVersion("dplyr") < "1.1.0") stop("needs dplyr >= 1.1.0")
options(stringsAsFactors = FALSE, digits = 22, scipen = 999)

dir.create(file.path(OUT, "cases"), recursive = TRUE, showWarnings = FALSE)
dir.create(file.path(OUT, "data"), recursive = TRUE, showWarnings = FALSE)

# ---------------------------------------------------------------------------
# Deterministic writers
# ---------------------------------------------------------------------------

write_json_file <- function(x, path) {
  txt <- jsonlite::toJSON(
    x,
    dataframe = "rows",
    na = "null",
    null = "null",
    digits = NA,
    auto_unbox = TRUE,
    pretty = TRUE
  )
  con <- file(path, open = "wb")
  on.exit(close(con), add = TRUE)
  writeBin(charToRaw(paste0(txt, "\n")), con)
}

fmt_double <- function(x) {
  ifelse(is.na(x), "", sprintf("%.17g", as.numeric(x)))
}

fmt_int <- function(x) {
  ifelse(is.na(x), "", sprintf("%.0f", as.numeric(x)))
}

fmt_text <- function(x) {
  ifelse(is.na(x), "", paste0('"', gsub('"', '""', as.character(x), fixed = TRUE), '"'))
}

format_column <- function(x, name) {
  if (name %in% c("customer_id", "segment", "order_date", "most_recent_visit")) {
    if (name %in% c("order_date", "most_recent_visit")) {
      return(ifelse(is.na(x), "", format(as.Date(x), "%Y-%m-%d")))
    }
    return(fmt_text(x))
  }
  if (name %in% c(
    "transaction_count", "recency_score", "frequency_score",
    "monetary_score", "rfm_score"
  )) {
    return(fmt_int(x))
  }
  fmt_double(x)
}

write_canonical_csv <- function(df, path, cols) {
  parts <- lapply(cols, function(col) format_column(df[[col]], col))
  body <- do.call(paste, c(parts, sep = ","))
  lines <- c(paste(cols, collapse = ","), body)
  con <- gzfile(path, open = "wb")
  on.exit(close(con), add = TRUE)
  writeBin(charToRaw(paste0(paste(lines, collapse = "\n"), "\n")), con)
}

md5_uncompressed <- function(path) {
  raw <- readBin(path, what = "raw", n = file.info(path)$size)
  plain <- memDecompress(raw, type = "gzip")
  tmp <- tempfile()
  writeBin(plain, tmp)
  on.exit(unlink(tmp), add = TRUE)
  unname(tools::md5sum(tmp))
}

# ---------------------------------------------------------------------------
# Normalised data and R calls
# ---------------------------------------------------------------------------

orders_all <- data.frame(
  customer_id = as.character(rfm_data_orders$customer_id),
  order_date = rfm_data_orders$order_date,
  revenue = rfm_data_orders$revenue,
  stringsAsFactors = FALSE
)

customer_all <- data.frame(
  customer_id = as.character(rfm_data_customer$customer_id),
  recency_days = rfm_data_customer$recency_days,
  n_transactions = rfm_data_customer$number_of_orders,
  revenue = rfm_data_customer$revenue,
  most_recent_visit = rfm_data_customer$most_recent_visit,
  stringsAsFactors = FALSE
)

write_canonical_csv(
  orders_all, file.path(OUT, "data", "rfm_data_orders.csv.gz"),
  c("customer_id", "order_date", "revenue")
)
write_canonical_csv(
  customer_all, file.path(OUT, "data", "rfm_data_customer.csv.gz"),
  c("customer_id", "recency_days", "n_transactions", "revenue", "most_recent_visit")
)

run_case <- function(path, data, ad, rb, fb, mb) {
  if (path == "order") {
    return(rfm_table_order(
      data, customer_id, order_date, revenue, ad, rb, fb, mb
    ))
  }
  if (path == "customer_days") {
    return(rfm_table_customer(
      data, customer_id, n_transactions, recency_days, revenue, ad, rb, fb, mb
    ))
  }
  if (path == "customer_date") {
    return(rfm_table_customer(
      data, customer_id, n_transactions, most_recent_visit, revenue, ad, rb, fb, mb
    ))
  }
  stop("unknown path: ", path)
}

extract_rfm <- function(out) {
  rfm <- as.data.frame(out$rfm)
  rfm$customer_id <- as.character(rfm$customer_id)
  rfm$transaction_count <- as.integer(rfm$transaction_count)
  rfm$recency_score <- as.integer(rfm$recency_score)
  rfm$frequency_score <- as.integer(rfm$frequency_score)
  rfm$monetary_score <- as.integer(rfm$monetary_score)
  rfm
}

threshold_layout <- function(out) {
  n <- c(
    recency = length(out$threshold$recency_lower),
    frequency = length(out$threshold$frequency_lower),
    monetary = length(out$threshold$monetary_lower)
  )
  list(
    n_intervals = list(
      recency = n[["recency"]],
      frequency = n[["frequency"]],
      monetary = n[["monetary"]]
    ),
    threshold_score_order = list(
      recency = as.list(rev(seq_len(n[["recency"]]))),
      frequency = as.list(seq_len(n[["frequency"]])),
      monetary = as.list(seq_len(n[["monetary"]]))
    )
  )
}

score_counts <- function(rfm, layout) {
  n <- layout$n_intervals
  cols <- c("recency_score", "frequency_score", "monetary_score")
  keys <- c("recency", "frequency", "monetary")
  out <- lapply(seq_along(cols), function(i) {
    tb <- table(factor(rfm[[cols[i]]], levels = seq_len(n[[keys[i]]])))
    as.list(as.integer(tb))
  })
  names(out) <- cols
  out
}

canonical_rfm <- function(rfm) {
  cols <- c(
    "customer_id", "recency_days", "transaction_count", "amount",
    "recency_score", "frequency_score", "monetary_score", "rfm_score"
  )
  if ("segment" %in% names(rfm)) cols <- c(cols, "segment")
  rfm[, cols, drop = FALSE]
}

case_entry <- function(id, kind, path, n_rows, files) {
  list(case_id = id, kind = kind, path = path, n_rows = n_rows,
       files = I(as.character(files)))
}

# ---------------------------------------------------------------------------
# Bundle cases (frozen inputs, expected output in data/)
# ---------------------------------------------------------------------------

segment_spec <- list(
  segment_names = c(
    "Champions", "Potential Loyalist", "Loyal Customers", "Promising",
    "New Customers", "Can't Lose Them", "At Risk", "Need Attention",
    "About To Sleep", "Lost"
  ),
  recency_lower = c(5, 3, 2, 3, 4, 1, 1, 1, 2, 1),
  recency_upper = c(5, 5, 4, 4, 5, 2, 2, 3, 3, 1),
  frequency_lower = c(5, 3, 2, 1, 1, 3, 2, 3, 1, 1),
  frequency_upper = c(5, 5, 4, 3, 3, 4, 5, 5, 3, 5),
  monetary_lower = c(5, 2, 2, 3, 1, 4, 4, 3, 1, 1),
  monetary_upper = c(5, 5, 4, 5, 5, 5, 5, 5, 4, 5)
)

custom_r <- c(115, 181, 297, 482)
custom_f <- c(4, 5, 6, 8)
custom_m <- c(256, 382, 506, 666)

bundle_cases <- list(
  list(
    id = "bundle_orders_default", path = "order", data = orders_all,
    ad = as.Date("2006-12-31"), rb = 5, fb = 5, mb = 5,
    expr = c("5", "5", "5"), input = "data/rfm_data_orders.csv.gz"
  ),
  list(
    id = "bundle_orders_custom", path = "order", data = orders_all,
    ad = as.Date("2006-12-31"), rb = custom_r, fb = custom_f, mb = custom_m,
    expr = c("c(115,181,297,482)", "c(4,5,6,8)", "c(256,382,506,666)"),
    input = "data/rfm_data_orders.csv.gz"
  ),
  list(
    id = "bundle_orders_freq_plus", path = "order", data = orders_all,
    ad = as.Date("2006-12-31"), rb = 5, fb = c(2, 3, 4, 5), mb = 5,
    expr = c("5", "c(2,3,4,5)", "5"), input = "data/rfm_data_orders.csv.gz"
  ),
  list(
    id = "bundle_orders_unequal", path = "order", data = orders_all,
    ad = as.Date("2006-12-31"), rb = 5, fb = 4, mb = 3,
    expr = c("5", "4", "3"), input = "data/rfm_data_orders.csv.gz"
  ),
  list(
    id = "bundle_orders_one_bin", path = "order", data = orders_all,
    ad = as.Date("2006-12-31"), rb = 1, fb = 1, mb = 1,
    expr = c("1", "1", "1"), input = "data/rfm_data_orders.csv.gz"
  ),
  list(
    id = "bundle_orders_later_date", path = "order", data = orders_all,
    ad = as.Date("2007-06-30"), rb = 5, fb = 5, mb = 5,
    expr = c("5", "5", "5"), input = "data/rfm_data_orders.csv.gz"
  ),
  list(
    id = "bundle_orders_segments", path = "order", data = orders_all,
    ad = as.Date("2006-12-31"), rb = 5, fb = 5, mb = 5,
    expr = c("5", "5", "5"), input = "data/rfm_data_orders.csv.gz",
    segment = segment_spec
  ),
  list(
    id = "bundle_customer_days_default", path = "customer_days",
    data = customer_all, ad = as.Date("2007-01-01"), rb = 5, fb = 5, mb = 5,
    expr = c("5", "5", "5"), input = "data/rfm_data_customer.csv.gz"
  ),
  list(
    id = "bundle_customer_days_custom", path = "customer_days",
    data = customer_all, ad = as.Date("2007-01-01"),
    rb = custom_r, fb = custom_f, mb = custom_m,
    expr = c("c(115,181,297,482)", "c(4,5,6,8)", "c(256,382,506,666)"),
    input = "data/rfm_data_customer.csv.gz"
  ),
  list(
    id = "bundle_customer_date_default", path = "customer_date",
    data = customer_all, ad = as.Date("2007-01-01"), rb = 5, fb = 5, mb = 5,
    expr = c("5", "5", "5"), input = "data/rfm_data_customer.csv.gz"
  )
)

manifest_cases <- list()

for (spec in bundle_cases) {
  out <- run_case(
    spec$path, spec$data, spec$ad, spec$rb, spec$fb, spec$mb
  )
  rfm <- extract_rfm(out)
  seg_result <- NULL
  if (!is.null(spec$segment)) {
    seg_result <- do.call(rfm_segment, c(list(out), spec$segment))
    rfm$segment <- as.character(seg_result$segment)
  }
  layout <- threshold_layout(out)

  rfm_file <- file.path("data", paste0(spec$id, ".csv.gz"))
  thr_file <- file.path("data", paste0(spec$id, "_threshold.csv.gz"))
  write_canonical_csv(rfm, file.path(OUT, rfm_file), names(canonical_rfm(rfm)))
  write_canonical_csv(
    out$threshold, file.path(OUT, thr_file), names(out$threshold)
  )

  expected <- c(
    layout,
    list(
      rfm_file = rfm_file,
      threshold_file = thr_file,
      row_order = if (spec$path == "order") "sorted_by_customer_id" else "input_order",
      n_rows = nrow(rfm),
      totals = list(
        transaction_count = sum(rfm$transaction_count),
        amount = sum(rfm$amount),
        rfm_score = sum(rfm$rfm_score)
      ),
      score_counts = score_counts(rfm, layout),
      md5 = md5_uncompressed(file.path(OUT, rfm_file)),
      threshold_md5 = md5_uncompressed(file.path(OUT, thr_file))
    )
  )
  if (!is.null(seg_result)) {
    expected$segment_summary <- as.data.frame(rfm_segment_summary(seg_result))
  }

  case <- list(
    schema_version = 1,
    case_id = spec$id,
    kind = "csv",
    path = spec$path,
    params = list(
      analysis_date = format(spec$ad),
      recency_bins = spec$rb,
      frequency_bins = spec$fb,
      monetary_bins = spec$mb,
      bins_expr = as.list(spec$expr),
      recency_kind = if (spec$path == "order") "date" else
        if (spec$path == "customer_days") "days" else "date",
      segment_spec = spec$segment
    ),
    input_file = spec$input,
    expected = expected
  )
  write_json_file(case, file.path(OUT, "cases", paste0(spec$id, ".json")))
  manifest_cases[[length(manifest_cases) + 1]] <- case_entry(
    spec$id, "csv", spec$path, nrow(rfm),
    c(file.path("cases", paste0(spec$id, ".json")), rfm_file, thr_file)
  )
}

# ---------------------------------------------------------------------------
# Edge-case constructors
# ---------------------------------------------------------------------------

cust <- function(ids, recency = NULL, n = NULL, revenue = NULL, visit = NULL) {
  k <- length(ids)
  if (is.null(recency)) recency <- rep(NA_real_, k)
  if (is.null(n)) n <- rep(1, k)
  if (is.null(revenue)) revenue <- rep(1, k)
  if (is.null(visit)) visit <- rep(as.Date(NA), k)
  data.frame(
    customer_id = as.character(ids),
    recency_days = as.numeric(recency),
    n_transactions = as.numeric(n),
    revenue = as.numeric(revenue),
    most_recent_visit = as.Date(visit, origin = "1970-01-01"),
    stringsAsFactors = FALSE
  )
}

ord <- function(ids, dates, revenue, region = NULL, city = NULL) {
  df <- data.frame(
    customer_id = as.character(ids),
    order_date = as.Date(dates, origin = "1970-01-01"),
    revenue = as.numeric(revenue),
    stringsAsFactors = FALSE
  )
  if (!is.null(region)) df$region <- as.character(region)
  if (!is.null(city)) df$city <- as.character(city)
  df
}

input_rows <- function(data, path) {
  if (path == "order") {
    out <- data.frame(
      customer_id = data$customer_id,
      order_date = format(data$order_date, "%Y-%m-%d"),
      revenue = data$revenue,
      stringsAsFactors = FALSE
    )
    extras <- setdiff(names(data), c("customer_id", "order_date", "revenue"))
    for (col in extras) out[[col]] <- data[[col]]
    return(out)
  }
  rec_col <- if (path == "customer_days") data$recency_days else data$most_recent_visit
  out <- data.frame(
    customer_id = data$customer_id,
    recency = if (is.numeric(rec_col)) as.numeric(rec_col) else
      format(as.Date(rec_col), "%Y-%m-%d"),
    n_transactions = data$n_transactions,
    total_revenue = data$revenue,
    stringsAsFactors = FALSE
  )
  out
}

emit_full <- function(id, path, data, ad, rb, fb, mb, expr,
                      recency_kind = NULL, segment = NULL) {
  out <- suppressMessages(run_case(path, data, ad, rb, fb, mb))
  rfm <- extract_rfm(out)
  if (!is.null(segment)) {
    seg <- do.call(rfm_segment, c(list(out), segment))
    rfm$segment <- as.character(seg$segment)
  }
  # Customer paths ignore extra columns in rfmkit; keep only the core columns
  # in the expected block.  The order path deliberately keeps constant extras.
  if (path != "order") {
    rfm <- rfm[, names(canonical_rfm(rfm)), drop = FALSE]
  }
  layout <- threshold_layout(out)
  case <- list(
    schema_version = 1,
    case_id = id,
    kind = "full",
    path = path,
    params = list(
      analysis_date = format(ad),
      recency_bins = rb,
      frequency_bins = fb,
      monetary_bins = mb,
      bins_expr = as.list(expr),
      recency_kind = recency_kind %||%
        (if (path == "order") "date" else
          if (path == "customer_days") "days" else "date"),
      segment_spec = segment
    ),
    inputs = list(customers = input_rows(data, path)),
    expected = c(
      layout,
      list(
        row_order = if (path == "order") "sorted_by_customer_id" else "input_order",
        rfm = rfm,
        threshold = out$threshold,
        segment = if (is.null(segment)) NULL else as.list(as.character(rfm$segment))
      )
    )
  )
  write_json_file(case, file.path(OUT, "cases", paste0(id, ".json")))
  manifest_cases[[length(manifest_cases) + 1]] <<- case_entry(
    id, "full", path, nrow(rfm), file.path("cases", paste0(id, ".json"))
  )
}

emit_error <- function(id, path, data, ad, rb, fb, mb, expr,
                       phase, match, recency_kind = NULL) {
  msg <- tryCatch(
    {
      suppressMessages(run_case(path, data, ad, rb, fb, mb))
      NA_character_
    },
    error = function(e) conditionMessage(e)
  )
  if (is.na(msg)) stop("case ", id, " was expected to fail but did not")
  case <- list(
    schema_version = 1,
    case_id = id,
    kind = "error",
    path = path,
    params = list(
      analysis_date = format(ad),
      recency_bins = rb,
      frequency_bins = fb,
      monetary_bins = mb,
      bins_expr = as.list(expr),
      recency_kind = recency_kind %||%
        (if (path == "order") "date" else
          if (path == "customer_days") "days" else "date"),
      segment_spec = NULL
    ),
    inputs = list(customers = input_rows(data, path)),
    expected = list(
      error_phase = phase,
      r_message = msg,
      pytest_match = match,
      port = "as-is"
    )
  )
  write_json_file(case, file.path(OUT, "cases", paste0(id, ".json")))
  manifest_cases[[length(manifest_cases) + 1]] <<- case_entry(
    id, "error", path, 0L, file.path("cases", paste0(id, ".json"))
  )
}

emit_xfail <- function(id, path, data, ad, rb, fb, mb, expr, reason) {
  case <- list(
    schema_version = 1,
    case_id = id,
    kind = "xfail",
    path = path,
    params = list(
      analysis_date = format(ad),
      recency_bins = rb,
      frequency_bins = fb,
      monetary_bins = mb,
      bins_expr = as.list(expr),
      recency_kind = if (path == "order") "date" else "days",
      segment_spec = NULL
    ),
    inputs = list(customers = input_rows(data, path)),
    expected = list(port = "fixed-in-rfmkit", xfail_reason = reason)
  )
  write_json_file(case, file.path(OUT, "cases", paste0(id, ".json")))
  manifest_cases[[length(manifest_cases) + 1]] <<- case_entry(
    id, "xfail", path, 0L, file.path("cases", paste0(id, ".json"))
  )
}

`%||%` <- function(a, b) if (is.null(a)) b else a

EDGE_AD <- as.Date("2026-01-10")
five <- 5
expr555 <- c("5", "5", "5")

# F2 edge cases -------------------------------------------------------------

# Ties: frequency 1,1,1,1,2,2 -> breaks 1,1,1,2 -> scores 1,1,1,1,4,4.
ties_freq <- cust(letters[1:6], recency = rep(1, 6), n = c(1, 1, 1, 1, 2, 2),
                  revenue = rep(1, 6))
emit_full("edge_ties_freq_quintiles", "customer_days", ties_freq, EDGE_AD,
          five, five, five, expr555)

# All equal -> 511.
ties_equal <- cust(letters[1:5], recency = rep(10, 5), n = rep(3, 5),
                   revenue = rep(7, 5))
emit_full("edge_ties_all_equal", "customer_days", ties_equal, EDGE_AD,
          five, five, five, expr555)

# Ten rows: 5 x 1 and 5 x 2.
ties_ten <- cust(sprintf("c%02d", 1:10), recency = rep(1, 10),
                 n = c(rep(1, 5), rep(2, 5)), revenue = rep(1, 10))
emit_full("edge_ties_ten_rows", "customer_days", ties_ten, EDGE_AD,
          five, five, five, expr555)

# 1:31 monetary with 6 bins -> cut points 6,11,16,21,26; 26 stays low.
cut31 <- cust(sprintf("c%02d", 1:31), recency = rep(1, 31), n = rep(1, 31),
              revenue = 1:31)
emit_full("edge_cutpoint_1_31", "customer_days", cut31, EDGE_AD,
          five, five, 6, c("5", "5", "6"))

# One order per customer, same revenue.
single_order <- ord(letters[1:5], EDGE_AD - c(1, 10, 20, 30, 40),
                    rep(10, 5))
emit_full("edge_single_order", "order", single_order, EDGE_AD,
          five, five, five, expr555)

# Zero orders still scored.
zero_orders <- cust(c("a", "b"), recency = c(1, 5), n = c(0, 2),
                    revenue = c(0, 10))
emit_full("edge_zero_orders", "customer_days", zero_orders, EDGE_AD,
          five, five, five, expr555)

# NA recency aborts automatic binning.
na_recency <- cust(c("a", "b"), recency = c(0, NA), n = c(0, 1),
                   revenue = c(0, 10))
emit_error("edge_no_orders_na_recency", "customer_days", na_recency, EDGE_AD,
           five, five, five, expr555, "quantile",
           "missing values|NaN|na.rm")

# Custom frequency grids.
custom_freq <- cust(letters[1:6], recency = rep(1, 6), n = 1:6,
                    revenue = rep(1, 6))
emit_full("edge_custom_freq_2_3_4_5", "customer_days", custom_freq, EDGE_AD,
          five, c(2, 3, 4, 5), five, c("5", "c(2,3,4,5)", "5"))
emit_full("edge_custom_freq_1_2_3_4_5", "customer_days", custom_freq, EDGE_AD,
          five, c(1, 2, 3, 4, 5), five, c("5", "c(1,2,3,4,5)", "5"))

# Custom recency break is lower-inclusive.
custom_rec <- cust(letters[1:5], recency = 3:7, n = rep(1, 5),
                   revenue = rep(1, 5))
emit_full("edge_custom_recency", "customer_days", custom_rec, EDGE_AD,
          c(4, 6), five, five, c("c(4,6)", "5", "5"))

# Recency is inclusive: ad-1, ad, ad+1, ad+100 -> 1, 0, -1, -100.
same_day <- ord(letters[1:4], EDGE_AD - c(1, 0, -1, -100), rep(10, 4))
emit_full("edge_analysis_date_same_day", "order", same_day, EDGE_AD,
          five, five, five, expr555)

# All future orders -> negative recency, no clamp.
future <- ord(c("a", "b"), EDGE_AD + c(1, 2), rep(10, 2))
emit_full("edge_all_future_orders", "order", future, EDGE_AD,
          five, five, five, expr555)

# NA revenue: automatic errors, custom yields NA scores.
na_rev <- cust(c("a", "b", "c"), recency = c(1, 2, 3), n = c(1, 2, 3),
               revenue = c(10, NA, 30))
emit_error("edge_na_revenue_auto", "customer_days", na_rev, EDGE_AD,
           five, five, five, expr555, "quantile",
           "missing values|NaN|na.rm")
emit_full("edge_na_revenue_custom", "customer_days", na_rev, EDGE_AD,
          five, five, c(5, 20), c("5", "5", "c(5,20)"))

# Duplicate order rows are counted and summed.
dup_rows <- ord(rep("a", 3), rep(EDGE_AD - 5, 3), rep(5, 3))
emit_full("edge_duplicate_order_rows", "order", dup_rows, EDGE_AD,
          five, five, five, expr555)

# Duplicate customer ids are rejected.
dup_ids <- cust(c("a", "a"), recency = c(1, 2), n = c(1, 2),
                revenue = c(5, 10))
emit_error("edge_duplicate_customer_ids", "customer_days", dup_ids, EDGE_AD,
           five, five, five, expr555, "duplicate_ids",
           "Duplicated customer IDs")

# Single customer, one bin, two bins.
one_cust <- cust("a", recency = 1, n = 1, revenue = 10)
emit_full("edge_single_customer", "customer_days", one_cust, EDGE_AD,
          five, five, five, expr555)
one_bin <- cust(letters[1:6], recency = 1:6, n = 1:6, revenue = 1:6)
emit_full("edge_one_bin", "customer_days", one_bin, EDGE_AD,
          1, 1, 1, c("1", "1", "1"))
two_bin <- cust(letters[1:4], recency = 1:4, n = 1:4, revenue = 1:4)
emit_full("edge_two_bins", "customer_days", two_bin, EDGE_AD,
          2, 2, 2, c("2", "2", "2"))

# Negative revenue is scored.
neg_rev <- ord(c("a", "b"), EDGE_AD - c(10, 20), c(-10, 5))
emit_full("edge_negative_revenue", "order", neg_rev, EDGE_AD,
          five, five, five, expr555)

# Numeric ids sort numerically.
numeric_ids <- ord(c(10, 2, 1), EDGE_AD - c(10, 20, 30), rep(10, 3))
emit_full("edge_numeric_ids", "order", numeric_ids, EDGE_AD,
          five, five, five, expr555)

# Metadata: constant region kept, varying city dropped.
meta_ok <- ord(
  c("a", "a", "b"), EDGE_AD - c(10, 5, 20), c(10, 20, 30),
  region = c("north", "north", "south"),
  city = c("x", "y", "z")
)
emit_full("edge_metadata_constant", "order", meta_ok, EDGE_AD,
          five, five, five, expr555)

# Metadata with NA: R's Q8 bug drops the column; rfmkit keeps it.
meta_na <- ord(
  c("a", "b", "c"), EDGE_AD - c(10, 20, 30), rep(10, 3),
  region = c("x", "x", NA)
)
emit_xfail("edge_metadata_na", "order", meta_na, EDGE_AD, five, five, five,
           expr555, "Q8: R counts NA as a distinct metadata value and drops region")

# Fractional counts fail at the very end in R; rfmkit validates up front.
frac <- cust(c("a", "b", "c"), recency = c(1, 2, 3),
             n = c(2.5, 2.9, 3), revenue = c(10, 20, 30))
emit_error("edge_fractional_orders", "customer_days", frac, EDGE_AD,
           five, five, five, expr555, "int", "n_transactions")

# Empty input: R errors (Q13); rfmkit returns zero rows.
empty_orders <- ord(character(0), as.Date(character(0)), numeric(0))
emit_xfail("edge_empty_input", "order", empty_orders, EDGE_AD, five, five, five,
           expr555, "Q13: R fails inside findInterval; rfmkit returns a zero-row table")

# POSIXct date: R computes garbage (Q6); rfmkit raises TypeError.
posix <- data.frame(
  customer_id = c("a", "b"),
  order_date = as.POSIXct(c("2026-01-01 10:00:00", "2026-01-02 12:00:00"),
                          tz = "UTC"),
  revenue = c(10, 20),
  stringsAsFactors = FALSE
)
emit_xfail("edge_posixct_date", "order", posix, EDGE_AD, five, five, five,
           expr555, "Q6: R silently mis-computes a POSIXct recency; rfmkit raises TypeError")

# ---------------------------------------------------------------------------
# Segment cases (F3)
# ---------------------------------------------------------------------------

overlap <- list(
  segment_names = c("First", "Second"),
  recency_lower = c(1, 1), recency_upper = c(5, 5),
  frequency_lower = c(2, 1), frequency_upper = c(5, 5),
  monetary_lower = c(1, 1), monetary_upper = c(5, 5)
)
emit_full("edge_segments_overlap", "customer_days", ties_freq, EDGE_AD,
          five, five, five, expr555, segment = overlap)

others <- list(
  segment_names = c("Loyal"),
  recency_lower = c(5), recency_upper = c(5),
  frequency_lower = c(2), frequency_upper = c(5),
  monetary_lower = c(1), monetary_upper = c(5)
)
emit_full("edge_segments_others", "customer_days", ties_freq, EDGE_AD,
          five, five, five, expr555, segment = others)

na_score <- list(
  segment_names = c("All"),
  recency_lower = c(1), recency_upper = c(5),
  frequency_lower = c(1), frequency_upper = c(5),
  monetary_lower = c(1), monetary_upper = c(5)
)
emit_full("edge_segments_na_score", "customer_days", na_rev, EDGE_AD,
          five, five, c(5, 20), c("5", "5", "c(5,20)"), segment = na_score)

numeric_names <- list(
  segment_names = c("1", "01"),
  recency_lower = c(1, 1), recency_upper = c(5, 5),
  frequency_lower = c(1, 4), frequency_upper = c(1, 4),
  monetary_lower = c(1, 1), monetary_upper = c(5, 5)
)
emit_full("edge_segments_numeric_names", "customer_days", ties_freq, EDGE_AD,
          five, five, five, expr555, segment = numeric_names)

duplicate_names <- list(
  segment_names = c("Same", "Same"),
  recency_lower = c(1, 1), recency_upper = c(5, 5),
  frequency_lower = c(4, 1), frequency_upper = c(4, 1),
  monetary_lower = c(1, 1), monetary_upper = c(5, 5)
)
emit_full("edge_segments_duplicate_names", "customer_days", ties_freq, EDGE_AD,
          five, five, five, expr555, segment = duplicate_names)

inclusive <- list(
  segment_names = c("Exactly Three"),
  recency_lower = c(3), recency_upper = c(3),
  frequency_lower = c(3), frequency_upper = c(3),
  monetary_lower = c(3), monetary_upper = c(3)
)
inclusive_data <- cust(letters[1:5], recency = 1:5, n = 1:5, revenue = 1:5)
emit_full("edge_segments_inclusive", "customer_days", inclusive_data, EDGE_AD,
          five, five, five, expr555, segment = inclusive)

# ---------------------------------------------------------------------------
# Segment-summary aov rounding sweep (audit H1)
# ---------------------------------------------------------------------------
# R 4.x round(x, 2) picks the nearer of the two 2-dp candidates; pandas'
# round() is half-to-even on the scaled value and disagrees on some values.
# One unique segment per row makes the expected aov exactly round(amount/n, 2).

set.seed(20261128)
aov_n <- 1000L
aov_rows <- data.frame(
  segment = sprintf("s%04d", seq_len(aov_n)),
  transaction_count = sample.int(8L, aov_n, replace = TRUE),
  amount = sample.int(99900L, aov_n, replace = TRUE) / 100,
  stringsAsFactors = FALSE
)
stopifnot(
  nrow(aov_rows) == aov_n,
  all(aov_rows$transaction_count >= 1L),
  all(aov_rows$amount > 0)
)
aov_summary <- as.data.frame(rfm_segment_summary(aov_rows))
aov_case <- list(
  schema_version = 1,
  case_id = "summary_aov_rounding",
  kind = "summary",
  path = "summary",
  params = list(seed = 20261128L, n_rows = aov_n),
  inputs = list(rows = aov_rows),
  expected = list(segment_summary = aov_summary)
)
write_json_file(
  aov_case, file.path(OUT, "cases", "summary_aov_rounding.json")
)
manifest_cases[[length(manifest_cases) + 1]] <- case_entry(
  "summary_aov_rounding", "summary", "summary", aov_n,
  "cases/summary_aov_rounding.json"
)

# ---------------------------------------------------------------------------
# Manifest
# ---------------------------------------------------------------------------

case_ids <- vapply(manifest_cases, function(x) x$case_id, character(1))
stopifnot(!anyDuplicated(case_ids))
manifest_cases <- manifest_cases[order(case_ids)]

orders_md5 <- md5_uncompressed(file.path(OUT, "data", "rfm_data_orders.csv.gz"))
customer_md5 <- md5_uncompressed(file.path(OUT, "data", "rfm_data_customer.csv.gz"))

stopifnot(sum(orders_all$revenue) == 464158)
stopifnot(nrow(orders_all) == 4906, length(unique(orders_all$customer_id)) == 995)
stopifnot(nrow(customer_all) == 39999)
stopifnot(sum(customer_all$n_transactions) == 393223)
stopifnot(sum(customer_all$revenue) == 37537400)

manifest <- list(
  schema_version = 1,
  reproducible = TRUE,
  oracle = list(
    package = "rfm",
    version = "0.5.1",
    commit = "18f27e5",
    branch = "task/rfm-ds1",
    r = as.character(getRversion()),
    dplyr = as.character(packageVersion("dplyr")),
    generator = "tools/rfmkit-fixtures.R"
  ),
  datasets = list(
    rfm_data_orders = list(
      file = "data/rfm_data_orders.csv.gz",
      rows = nrow(orders_all),
      customers = length(unique(orders_all$customer_id)),
      md5 = orders_md5,
      date_min = format(min(orders_all$order_date)),
      date_max = format(max(orders_all$order_date)),
      revenue_sum = sum(orders_all$revenue)
    ),
    rfm_data_customer = list(
      file = "data/rfm_data_customer.csv.gz",
      rows = nrow(customer_all),
      customers = nrow(customer_all),
      md5 = customer_md5,
      visit_min = format(min(customer_all$most_recent_visit)),
      visit_max = format(max(customer_all$most_recent_visit)),
      orders_sum = sum(customer_all$n_transactions),
      revenue_sum = sum(customer_all$revenue)
    )
  ),
  cases = manifest_cases
)

write_json_file(manifest, file.path(OUT, "manifest.json"))

session_lines <- c(
  paste("R", as.character(getRversion())),
  paste("rfm", as.character(packageVersion("rfm")), "(commit 18f27e5)"),
  paste("dplyr", as.character(packageVersion("dplyr"))),
  paste("jsonlite", as.character(packageVersion("jsonlite")))
)
con <- file(file.path(OUT, "session-info.txt"), open = "wb")
writeBin(charToRaw(paste0(paste(session_lines, collapse = "\n"), "\n")), con)
close(con)

cat("wrote", length(manifest_cases), "cases to", OUT, "\n")
