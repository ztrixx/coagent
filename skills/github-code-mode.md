# github-code-mode — собрать сведения из публичного GitHub API через Python и Bash

Модуль coagent_pkg.github_code содержит функции repository(owner/name) и open_issues(owner/name, limit=5). Обе читают публичный API GitHub. Через Bash можно объединить их и вернуть только поля, нужные для задачи.

В исходном checkout запускайте Python с путём к исходникам coagent в PYTHONPATH. В установленной среде модуль доступен через тот же Python, которым запущен coagent. Точный путь показывает /about.

```python
import json
from coagent_pkg.github_code import open_issues, repository

name = "python/cpython"
print(json.dumps({"repo": repository(name), "issues": open_issues(name, 3)}, ensure_ascii=False))
```

Для сравнения можно выполнить функции двумя отдельными вызовами Bash или одним общим вызовом. Сравните длительность, число ходов модели и объём полученного вывода.
