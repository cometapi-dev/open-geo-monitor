from concurrent.futures import ThreadPoolExecutor
from itertools import product

from . import api, classify, prompts


def design(config, prompt_set, options, demo=False):
    return dict(prompt_set_hash=prompt_set['prompt_set_hash'], demo=demo,
                brands=prompts.brands(config), target=config['brand'], models=list(options.models),
                runs=options.runs, classifier_version=classify.VERSION, max_tokens=options.max_tokens)


def scan(config, prompt_set, options, *, transport=api.request, demo=False):
    names = prompts.brands(config)
    checked = prompts.validate(prompt_set['prompts'], names)
    jobs = product(checked['prompts'], options.models, range(1, options.runs + 1))

    def collect(job):
        question, model, run = job
        record = transport(model, question['text'], options)
        record.update(prompt_id=question['id'], kind=question['kind'], run=run, assessments={})
        if record['status'] == 'valid':
            record['assessments'] = {name: classify.classify(record['answer'], aliases)
                                     for name, aliases in names.items()}
        return record

    with ThreadPoolExecutor(max_workers=options.concurrency) as pool:
        records = list(pool.map(collect, jobs))
    snapshot = dict(design(config, checked, options, demo), prompts=checked['prompts'],
                    created_utc=api.utc(), endpoint=api.ENDPOINT,
                    timeout=options.timeout, concurrency=options.concurrency, records=records)
    if 'generation' in prompt_set:
        snapshot['generation'] = prompt_set['generation']
    return snapshot
