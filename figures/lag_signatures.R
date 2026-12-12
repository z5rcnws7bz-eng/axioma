# Draw the verified directed conditional signature in two physical sizes.
library(ggplot2)

args <- commandArgs(trailingOnly = TRUE)
directory <- if (length(args)) args[[1]] else "figures"
cells <- read.csv(file.path(directory, "lag_signatures.csv"),
                  colClasses = c("integer", "character", "integer", "character", "character", "character"))
stopifnot(nrow(cells) == 24L, !anyDuplicated(cells[c("lag", "network", "mask")]))
accent <- "#9E3E20"
ink <- "#202020"
family <- "Times"
source_sets <- unique(cells[order(cells$mask), c("mask", "source_set")])
math_sets <- lapply(gsub("[{}]", "", source_sets$source_set), function(set) {
  letters <- strsplit(set, ", ", fixed = TRUE)[[1]]
  tokens <- paste0("italic(", letters, ")", collapse = ', ", ", ')
  parse(text = paste0('paste("{", ', tokens, ', "}")'))[[1]]
})

# Leave a gap between the two lag groups, with the network named on each row.
cells$y <- ifelse(cells$lag == 1L, 4.45, 2) - (cells$network == "G")
cells$fill <- ifelse(cells$highlight == "yes", accent,
                     ifelse(cells$bits == "0", "white", "#DEDEDE"))
cells$ink <- ifelse(cells$highlight == "yes", "white", ink)

render_signature <- function(stem, width, height, label_size) {
  row_labels <- data.frame(x = 0.28, y = c(4.45, 3.45, 2, 1), label = c("F", "G", "F", "G"))
  lag_labels <- data.frame(x = -0.03, y = c(3.95, 1.5), label = c("Lag 1", "Lag 2"))
  fig <- ggplot(cells, aes(x = mask, y = y)) +
    geom_tile(aes(fill = fill), width = 0.98, height = 0.96,
              colour = "#9F9F9F", linewidth = 0.24) +
    geom_text(aes(label = bits, colour = ink), family = family, size = label_size, size.unit = "pt") +
    geom_text(data = row_labels, aes(x, y, label = label), inherit.aes = FALSE,
              family = family, fontface = "italic", size = label_size, size.unit = "pt", hjust = 1) +
    geom_text(data = lag_labels, aes(x, y, label = label), inherit.aes = FALSE,
              family = family, size = label_size * 0.88, size.unit = "pt", hjust = 1) +
    annotate("segment", x = 0.06, xend = 0.06, y = 2.97, yend = 4.93, linewidth = 0.35, colour = "#8A8A8A") +
    annotate("segment", x = 0.06, xend = 0.06, y = 0.52, yend = 2.48, linewidth = 0.35, colour = "#8A8A8A") +
    scale_fill_identity() + scale_colour_identity() +
    scale_x_continuous(breaks = source_sets$mask, labels = as.expression(math_sets),
                       limits = c(-0.95, 6.52), expand = expansion(0)) +
    scale_y_continuous(limits = c(0.46, 4.99), expand = expansion(0)) +
    labs(x = expression("Source coordinates " * italic(A)), y = NULL,
         title = expression(italic(S)[3] == italic(I)(italic(X)[italic(A)] * ";" ~
                              italic(Y)[italic(B)] ~ "|" ~ italic(X)[italic(B)]) ~ "(bits)")) +
    theme_void(base_family = family, base_size = label_size) +
    theme(
      plot.background = element_rect(fill = "white", colour = NA),
      plot.title.position = "plot",
      plot.title = element_text(colour = ink, size = label_size, margin = margin(b = label_size * 0.55)),
      axis.text.x = element_text(colour = ink, size = label_size, margin = margin(t = label_size * 0.35)),
      axis.title.x = element_text(colour = ink, size = label_size * 0.9, margin = margin(t = label_size * 0.45)),
      plot.margin = margin(3, 6, 3, 4)
    )
  ggsave(file.path(directory, paste0(stem, ".pdf")), plot = fig, device = grDevices::pdf,
         family = family, width = width, height = height, units = "in", bg = "white")
}

render_signature("lag_signatures", 5.35, 2.05, 11)
render_signature("lag_signatures_slide", 10.85, 3.8, 24)
