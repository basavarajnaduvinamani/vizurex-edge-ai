# VisureX app build log

## T-01

Added the installable entry point and separate demo and plant boot modes. The demo delegates to the existing simulator, and plant mode starts with health and the shared private network policy. Plant routes will be added by later cards.

## T-02

Moved the application layout and local assets into the package. Demo and plant share a base template. The compact sample indicator follows UI_CLEANUP. Added Playwright 1.51.1 and an Ubuntu browser check.
