# Como trazer as mudanças da AP2 para o repositório original

Este guia é para **Henrique Lima e Severino Sobrinho**, autores do CircuitCrash original
([henriquelm-io/dsai-ap1-circuitcrash](https://github.com/henriquelm-io/dsai-ap1-circuitcrash)).

O projeto continuou no fork
[LeidySts/dsai-ap2-circuitcrash](https://github.com/LeidySts/dsai-ap2-circuitcrash),
feito por Leidiane Santos e Didimo Luan na AP2. Nada foi alterado no repositório de vocês.
Se quiserem trazer as mudanças, há dois caminhos. Escolham **um**.

---

## Opção 1: pelo site do GitHub (mais fácil)

1. Abram o repositório original: `henriquelm-io/dsai-ap1-circuitcrash`.
2. Cliquem em **Pull requests** → **New pull request**.
3. Cliquem em **compare across forks**.
4. Configurem assim:
   - **base repository:** `henriquelm-io/dsai-ap1-circuitcrash`, **base:** `main`
   - **head repository:** `LeidySts/dsai-ap2-circuitcrash`, **compare:** `main`
5. Cliquem em **Create pull request**.
6. Esperem o CI terminar (✓ verde) e revisem os arquivos na aba **Files changed**.
7. Se estiver tudo certo, cliquem em **Merge pull request** → **Confirm merge**.

Se o GitHub avisar que há **conflitos**, usem a Opção 2, que dá mais controle.

---

## Opção 2: pelo terminal

Dentro da pasta do repositório original, no computador de vocês:

```bash
# 1. Garantir que a main está atualizada
git switch main
git pull

# 2. Adicionar o fork da AP2 como um "remote" (só na primeira vez)
git remote add ap2 https://github.com/LeidySts/dsai-ap2-circuitcrash.git

# 3. Baixar as mudanças da AP2
git fetch ap2

# 4. Criar um branch separado para testar antes de mexer na main
git switch -c atualizacao-ap2
git merge ap2/main
```

Se aparecer conflito, o Git mostra quais arquivos têm conflito. Abram cada um, escolham o
que deve ficar, salvem e rodem:

```bash
git add <arquivo>
git commit
```

Depois, **rodem as verificações do projeto** (as mesmas do `AGENTS.md` / skill `/commit`):

```bash
pytest
ruff check .
ruff format --check .
mypy src
```

Se tudo passar, enviem o branch e abram um PR para a `main`:

```bash
git push -u origin atualizacao-ap2
```

---

## O que mudou na AP2

Vejam a lista completa na aba **Pull requests → Closed** do fork. Os principais pontos:

- Regras da partida adaptadas para **vários jogadores**, cada um com sua mão e sua vez.
- **Jogar contra o computador**: bots nos níveis fácil, médio e difícil
  (spec em `SPEC/2026-11-30-bots.md`).
- Contagem de linhas do README atualizada.
- Todas as mudanças seguem o fluxo do Spec Kit, com spec, plan e tasks antes do código, e
  trailers `Agent:` e `Spec:` nos commits.

---

## Dúvidas

Falem com Leidiane Santos ([@LeidySts](https://github.com/LeidySts)) ou
Didimo Luan ([@DLuanNeves](https://github.com/DLuanNeves)).
