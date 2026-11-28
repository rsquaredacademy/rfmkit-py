#!/usr/bin/env Rscript
# Verify rfmkit's six-segment R x FM scheme against R rfm 0.5.1.
#
# Run from the repository root (or pass the root as the first argument):
#
#     Rscript tools/check-seg6.R
#
# The script scores the bundled Lumaquill Online orders exactly as the docs do:
# rfm_table_order() with the default five bins and analysis date 2026-01-01.
# FM is R's round((F + M) / 2); the six segments are a direct 5 x 5 map of
# (recency_score, FM), so every customer lands in exactly one segment.

suppressPackageStartupMessages(library(rfm))

args <- commandArgs(trailingOnly = TRUE)
root <- if (length(args) > 0) args[[1]] else "."
orders <- read.csv(
  file.path(root, "src", "rfmkit", "data", "orders.csv"),
  stringsAsFactors = FALSE
)
orders$order_date <- as.Date(orders$order_date)

cat("R", paste(R.version$major, R.version$minor, sep = "."),
    "| rfm", as.character(packageVersion("rfm")), "\n\n")

# R's round() is IEC 60559, i.e. half to even. Show the .5 cases explicitly.
cat("R round() on halves:", round(2.5), round(3.5), round(-2.5), "\n\n")

table <- rfm_table_order(
  data = orders[, c("customer_id", "order_date", "revenue")],
  customer_id = customer_id,
  order_date = order_date,
  revenue = revenue,
  analysis_date = as.Date("2026-01-01"),
  recency_bins = 5,
  frequency_bins = 5,
  monetary_bins = 5
)
rfm <- as.data.frame(table$rfm)
rfm$fm <- round((rfm$frequency_score + rfm$monetary_score) / 2)

# The 5 x 5 R x FM map. Written as if/else for the same first-match semantics
# as numpy.select in the Python docs example.
seg6 <- function(r, fm) {
  if (r >= 4 && fm >= 4) {
    "Champions"
  } else if ((r == 3 && fm >= 4) || (r >= 4 && fm == 3)) {
    "Loyal"
  } else if (r >= 4 && fm <= 2) {
    "New / promising"
  } else if (r == 3 && fm <= 3) {
    "Needs attention"
  } else if (r <= 2 && fm >= 3) {
    "At risk (high value)"
  } else {
    "Lost / hibernating"
  }
}

rfm$segment <- mapply(seg6, rfm$recency_score, rfm$fm)
stopifnot(!anyNA(rfm$segment), nrow(rfm) == 1000L)

levels6 <- c(
  "Champions", "Loyal", "New / promising", "Needs attention",
  "At risk (high value)", "Lost / hibernating"
)
rfm$segment <- factor(rfm$segment, levels = levels6)

total_customers <- nrow(rfm)
total_revenue <- sum(rfm$amount)
out <- do.call(rbind, lapply(levels6, function(s) {
  d <- rfm[rfm$segment == s, ]
  data.frame(
    segment = s,
    customers = nrow(d),
    pct_customers = 100 * nrow(d) / total_customers,
    revenue = sum(d$amount),
    pct_revenue = 100 * sum(d$amount) / total_revenue,
    revenue_per_customer = sum(d$amount) / nrow(d),
    aov = sum(d$amount) / sum(d$transaction_count),
    median_days = median(d$recency_days),
    stringsAsFactors = FALSE
  )
}))

cat("Six segments (R rfm 0.5.1, Lumaquill Online, 2026-01-01, 5 bins)\n")
cat(sprintf(
  "%-22s %9s %7s %9s %12s %8s %7s\n",
  "segment", "customers", "% cust", "% revenue", "rev/customer", "AOV",
  "median"
))
for (i in seq_len(nrow(out))) {
  cat(sprintf(
    "%-22s %9d %6.1f%% %8.1f%% %12.2f %8.2f %7.1f\n",
    out$segment[i], out$customers[i], out$pct_customers[i],
    out$pct_revenue[i], out$revenue_per_customer[i], out$aov[i],
    out$median_days[i]
  ))
}
cat(sprintf(
  "%-22s %9d\n", "Total", total_customers
))

cat("\nCustomers per (R, FM) cell:\n")
print(table(rfm$recency_score, rfm$fm))

cat("\nMachine-readable totals (customers, revenue to the cent):\n")
cat(sprintf("%-22s %9s %12s %8s %11s\n",
            "segment", "customers", "revenue", "aov", "median_days"))
for (i in seq_len(nrow(out))) {
  cat(sprintf(
    "%-22s %9d %12.2f %8.2f %11.1f\n",
    out$segment[i], out$customers[i], out$revenue[i], out$aov[i],
    out$median_days[i]
  ))
}
cat(sprintf("total revenue %.2f\n", total_revenue))
