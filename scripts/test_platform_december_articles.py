#!/usr/bin/env python3
"""Check December 17 articles for complete translations, citations and rendered navigation."""
import argparse
from datetime import date
import json
from html.parser import HTMLParser
from pathlib import Path
import re
from urllib.parse import urlsplit
import xml.etree.ElementTree as ET

from validate_site import BASE, PageParser, REQUIRED, locale_slug, validate_language_alternates

ROOT=Path(__file__).resolve().parents[1]
LOCALES=sorted(p.stem for p in (ROOT/'_data/blog_index').glob('*.json'))
SLUGS=(
    'meta-project-vellum-books-ai-training',
    'meta-oleksandra-matviichuk-facebook-disabled',
    'meta-bisan-owda-instagram-restored',
    'tiktok-eu-addictive-design-fine',
    'google-schools-ai-search-access',
)
TRANSLATED=('article_title','seo_title','description','published_label','display_date',
            'sources_checked_label','display_sources_check','publisher_note','image_alt')
PRESERVED=('layout','translation_key','published_on','updated_on','sources_checked_on',
           'section_tag','show_article_cta','store_url','social_image','source_updated_on')

def read_source(path):
    _,header,body=path.read_text().split('---',2)
    meta={k:json.loads(v) for line in header.splitlines() if line.strip()
          for k,v in [line.split(':',1)]}
    return meta,body

def prefix(lang):
    return '' if lang=='en' else '/'+locale_slug(lang)

class Body(HTMLParser):
    def __init__(self,raw,lang='en'):
        super().__init__(convert_charrefs=True)
        self.events=[];self.text=[];self.links=[];self.ids=set();self.lang=lang
        self.feed(raw)
    def handle_starttag(self,tag,attrs):
        normalized=[]
        for k,v in attrs:
            if k=='href':
                self.links.append(v)
                if self.lang!='en' and v.startswith(prefix(self.lang)+'/'):
                    v=v[len(prefix(self.lang)):]
            if k=='id':self.ids.add(v)
            if k=='hreflang' and v=='en':continue
            normalized.append((k,v))
        self.events.append(('start',tag,sorted(normalized)))
    def handle_endtag(self,tag):self.events.append(('end',tag))
    def handle_data(self,data):
        if data.strip():self.text.append(data.strip())

def hub_date(lang):
    hub = (ROOT/(prefix(lang)+'/blog/index.html').lstrip('/')).read_text()
    dates = re.findall(r'^last_modified_at: "(\d{4}-\d{2}-\d{2})"$', hub, re.M)
    assert len(dates) == 1, (lang, 'missing or duplicate blog modification date')
    return date.fromisoformat(dates[0])


def check_sources(locales):
    catalogue=json.loads((ROOT/'_data/blog_sections.json').read_text())
    declared={c['href']:c for cards in catalogue.values() for c in cards}
    scopes={}
    hub_dates = {lang: hub_date(lang) for lang in locales}
    for index,slug in enumerate(SLUGS):
        href=f'/blog/{slug}.html'
        section='meta-record' if index<3 else 'platforms-creators'
        assert sum(c['href']==href for c in catalogue[section])==1,(slug,'catalogue placement')
        assert set(declared[href]['locales'])==set(LOCALES),(slug,'language coverage')
        scopes[href]=set(LOCALES)
        source_meta,source_raw=read_source(ROOT/href.lstrip('/'))
        original=Body(source_raw)
        expected_published='2026-11-27' if index==4 else '2026-12-17'
        assert source_meta['published_on']==expected_published,(slug,'original publication date')
        for lang in locales:
            path=ROOT/(prefix(lang)+href).lstrip('/')
            meta,raw=read_source(path);body=Body(raw,lang)
            assert meta['lang']==lang and meta['permalink']==prefix(lang)+href,(path,'identity')
            for field in PRESERVED:assert meta.get(field)==source_meta.get(field),(path,field)
            assert meta['updated_on']==meta['sources_checked_on']=='2026-12-17',(path,'update date')
            for field in TRANSLATED+('updated_label','display_source_update') if index==4 else TRANSLATED:
                assert isinstance(meta.get(field),str) and meta[field].strip(),(path,field)
                if lang!='en':assert meta[field]!=source_meta[field],(path,'untranslated metadata',field)
            assert body.events==original.events,(path,'missing paragraphs, changed source links or markup')
            if lang!='en':
                assert body.text!=original.text,(path,'English article body')
                untranslated=set(t for t in original.text if len(t)>70)&set(body.text)
                assert not untranslated,(path,'untranslated passages',untranslated)
            assert not re.search(r'\{\{|\{%|\[TRANSLATE|\bTODO\b',raw),(path,'placeholder')
            copy=json.loads((ROOT/'_data/blog_index'/f'{lang}.json').read_text())['cards'][href]
            assert copy=={'title':meta['article_title'],'summary':meta['description']},(path,'card copy')
            for link in body.links:
                parsed=urlsplit(link)
                if not link.startswith('/') or link.startswith('//'):continue
                target=ROOT/parsed.path.lstrip('/')
                if parsed.path.endswith('/'):target/='index.html'
                assert target.is_file(),(path,'broken internal link',link)
                basepath=parsed.path
                if lang!='en' and basepath.startswith(prefix(lang)+'/'):basepath=basepath[len(prefix(lang)):]
                localized=ROOT/(prefix(lang)+basepath).lstrip('/')
                if basepath.endswith('/'):localized/='index.html'
                if lang!='en' and localized.is_file():
                    assert parsed.path.startswith(prefix(lang)+'/'),(path,'missed local reading link',link)
            assert hub_dates[lang] >= date.fromisoformat(meta['updated_on']), (lang, 'stale blog date')
    return scopes

def check_rendered(site,scopes):
    pages={};records=[]
    xml=ET.parse(site/'sitemap.xml')
    ns={'s':'http://www.sitemaps.org/schemas/sitemap/0.9'}
    dates={e.findtext('s:loc',namespaces=ns):e.findtext('s:lastmod',namespaces=ns)
           for e in xml.findall('s:url',ns)}
    for lang in LOCALES:
        hub=(site/(prefix(lang)+'/blog/index.html').lstrip('/')).read_text()
        cards=re.findall(r'<a\b[^>]*href="([^"]+)"[^>]*class="post-card"',hub)
        for slug in SLUGS:
            relative=Path((prefix(lang)+f'/blog/{slug}.html').lstrip('/'))
            raw=(site/relative).read_text();page=PageParser();page.feed(raw)
            url=BASE+'/'+relative.as_posix()
            assert cards.count('/'+relative.as_posix())==1,(relative,'localized card')
            assert page.lang==lang and page.canonicals==[url],(relative,'canonical language')
            assert page.h1==page.main_count==1,(relative,'headings and landmarks')
            assert all(page.metas.get(k,'').strip() for k in REQUIRED),(relative,'SEO metadata')
            assert 'class="disclosure ai-disclosure"' in raw,(relative,'LLM disclosure')
            assert '{{' not in raw and '{%' not in raw,(relative,'unrendered Liquid')
            if lang=='ar':assert 'dir="rtl"' in raw.split('<head>')[0],(relative,'Arabic RTL')
            schemas=[n for s in page.jsonld for d in [json.loads(s)] for n in d.get('@graph',[d]) if n.get('@type')=='BlogPosting']
            assert len(schemas)==1,(relative,'article schema')
            meta,_=read_source(ROOT/relative);schema=schemas[0]
            assert schema['datePublished']==meta['published_on'] and schema['dateModified']=='2026-12-17',(relative,'schema dates')
            assert schema['inLanguage']==lang,(relative,'schema language')
            assert dates[url]=='2026-12-17',(relative,'sitemap date')
            pages[url]=page;records.append((url,page,relative))
        assert dates[BASE+prefix(lang)+'/blog/'] == hub_date(lang).isoformat(),(lang,'hub sitemap date')
    for url,page,relative in records:
        assert not validate_language_alternates(url,page,relative,pages,scopes),(relative,'language links')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-only',action='store_true')
    parser.add_argument('--locales',nargs='+',default=LOCALES)
    parser.add_argument('--rendered-dir',type=Path,default=ROOT/'_site')
    args=parser.parse_args();scopes=check_sources(args.locales)
    if not args.source_only:
        assert args.locales==LOCALES,'Rendered checks require every locale'
        check_rendered(args.rendered_dir,scopes)
    print(f'Validated {len(SLUGS)*len(args.locales)} articles: content structure, citations, dates and cards'+
          ('.' if args.source_only else ', rendered metadata, reciprocal languages, RTL and sitemap.'))
