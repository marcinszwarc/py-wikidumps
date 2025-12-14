from argparse import ArgumentParser, FileType
from datetime import datetime
import re
from typing import Literal
from . import getViewsForArticle, getViewsForArticles

DATE_PATTERN = re.compile(r'^\d{4}-\d{2}-\d{2}$')


def parseTimestamp(timestamp: str, mode: Literal['start', 'end'] = 'start') -> datetime:
    if DATE_PATTERN.match(timestamp):
        if mode == 'start':
            return datetime.strptime(timestamp, '%Y-%m-%d')
        else:
            return datetime.strptime(timestamp, '%Y-%m-%d').replace(hour=23, minute=59, second=59, microsecond=999999)
    else:
        if mode == 'start':
            return datetime.strptime(timestamp, '%Y-%m-%d %H:%M:%S')
        else:
            return datetime.strptime(timestamp, '%Y-%m-%d %H:%M:%S').replace(microsecond=999999)


def normalizeTitle(title: str) -> str:
    return title.replace(' ', '_')


def processSingle(title: str, project: str, start: datetime, end: datetime, output):
    views = getViewsForArticle(title, project, start, end)
    if output:
        output.write(f'{title}\t{project}\t{start.strftime("%Y-%m-%d %H:%M:%S")}\t{end.strftime("%Y-%m-%d %H:%M:%S")}\t{views}\n')
    else:
        print(views)


def processMultiple(rows: list[tuple[str, str, datetime, datetime]], output):
    results = getViewsForArticles(rows)
    for key, views in results.items():
        title, project, start, end = key
        resultLine = f'{title}\t{project}\t{start.strftime("%Y-%m-%d %H:%M:%S")}\t{end.strftime("%Y-%m-%d %H:%M:%S")}\t{views}\n'
        if output:
            output.write(resultLine)
        else:
            print(resultLine, end='')


def main():
    parser = ArgumentParser(add_help=False)
    parser.add_argument('--file', '-f', type=FileType('r', encoding='utf-8'), help='Path to a file containing article specifications, instead of specifying as command line arguments.')
    parser.add_argument('--output', '-o', type=FileType('w', encoding='utf-8'), help='Path to output file. Defaults to stdout.')
    args, _ = parser.parse_known_args()

    if args.file:
        fileParser = ArgumentParser(parents=[parser], prog='python -m wikidumps.pageviews', description='Wikidumps Pageviews CLI')
        fileArgs = fileParser.parse_args() # Even though we don't use fileArgs, this is needed to show help properly
        rows = []
        for line in args.file:
            parts = line.strip().split('\t')
            if len(parts) < 4:
                continue
            title, project, startStr, endStr = parts[:4]
            title = normalizeTitle(title)
            start = parseTimestamp(startStr, 'start')
            end = parseTimestamp(endStr, 'end')
            rows.append((title, project, start, end))
        processMultiple(rows, args.output)
    else:
        inlineParser = ArgumentParser(parents=[parser], prog='python -m wikidumps.pageviews', description='Wikidumps Pageviews CLI')
        inlineParser.add_argument('title', type=str, help='Title of the article.')
        inlineParser.add_argument('project', type=str, help='Project of the article (e.g., en.wikipedia).')
        inlineParser.add_argument('start', type=str, help='Start date or datetime ("YYYY-MM-DD" or "YYYY-MM-DD HH:MM:SS").')
        inlineParser.add_argument('end', type=str, help='End date or datetime, inclusive ("YYYY-MM-DD" or "YYYY-MM-DD HH:MM:SS").')
        inlineArgs = inlineParser.parse_args()
        processSingle(
            normalizeTitle(inlineArgs.title),
            inlineArgs.project,
            parseTimestamp(inlineArgs.start, 'start'),
            parseTimestamp(inlineArgs.end, 'end'),
            args.output
        )

if __name__ == '__main__':
    main()