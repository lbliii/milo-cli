---
title: "How Milo models commands and terminal apps"
draft: false
weight: 10
lang: en
type: doc
description: "Explore the architecture, configuration and concurrency decisions behind Milo applications."
keywords: [about, philosophy, architecture, concepts, lifecycle, thread safety]
tags: [about]
icon: info
nav_title: "About"
---

Background on Milo's philosophy, architecture, concepts, free-threading model,
and ecosystem.

| Aspect | Milo's approach |
|--------|----------------|
| **State** | Immutable dicts or frozen dataclasses — never mutated |
| **Updates** | Pure reducer functions — deterministic, testable |
| **Views** | [Kida](https://lbliii.github.io/kida/) templates — declarative, hot-reloadable |
| **Effects** | Generator-based sagas — explicit, composable, thread-pool parallel |
| **Concurrency** | Python 3.14t free-threading — no GIL contention |

:::{child-cards}
:include: pages
:fields: title, description, icon
:::
