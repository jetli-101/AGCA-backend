import json
import logging
from agents.services.engine import register_runner
from agents.services.ai_service import call_ollama, call_ollama_json
from agents.services.web_service import analyse_website, search_businesses
from agents.services.comms_service import send_sms, send_email

logger = logging.getLogger(__name__)


@register_runner('business discovery agent')
def run_discovery_scout(agent, task):
    input_data = task.input_data or {}
    industry = input_data.get('industry', 'technology services')
    country = input_data.get('country', 'Uganda')

    businesses = search_businesses(industry, country)

    scored = []
    for biz in businesses[:5]:
        analysis = call_ollama_json(
            f'Analyse this business for digital transformation opportunity:\n'
            f'Name: {biz["name"]}\nDescription: {biz["description"]}\n'
            f'Industry: {industry}, Country: {country}\n'
            f'Rate opportunity_score 0-100, list technology_gaps, recommended_services, opportunity_summary.',
            system_prompt='You are a business opportunity analyst. Return JSON with: opportunity_score, opportunity_summary, technology_gaps (list), recommended_services (list).'
        )
        biz.update(analysis)
        scored.append(biz)

    from discovery.models import DiscoveredBusiness
    created = 0
    for biz in scored:
        if not DiscoveredBusiness.objects.filter(name=biz.get('name', '')[:200]).exists():
            DiscoveredBusiness.objects.create(
                name=biz.get('name', 'Unknown')[:200],
                website=biz.get('website', '')[:500],
                industry=industry[:100],
                country=country[:100],
                description=biz.get('description', '')[:1000],
                discovery_source='AI Discovery Scout',
                discovery_method='automated_search',
                opportunity_score=min(100, max(0, int(biz.get('opportunity_score', 50)))),
                opportunity_summary=biz.get('opportunity_summary', '')[:1000],
                technology_gaps=biz.get('technology_gaps', []),
                recommended_services=biz.get('recommended_services', []),
                discovered_by_agent=True,
                agent_name=agent.name,
            )
            created += 1

    return {'businesses_found': len(businesses), 'analysed': len(scored), 'created': created}


@register_runner('website intelligence agent')
def run_web_analyst(agent, task):
    input_data = task.input_data or {}
    url = input_data.get('url', '')

    if not url:
        from discovery.models import DiscoveredBusiness
        businesses = DiscoveredBusiness.objects.filter(
            has_website=True, website__gt=''
        ).exclude(website_quality='good').order_by('-opportunity_score')[:5]

        results = []
        for biz in businesses:
            analysis = analyse_website(biz.website)
            biz.website_quality = analysis['design_quality']
            biz.save(update_fields=['website_quality'])

            from discovery.models import WebsiteAnalysis
            WebsiteAnalysis.objects.update_or_create(
                business=biz,
                defaults={
                    'url': biz.website,
                    'is_responsive': analysis['is_responsive'],
                    'has_ssl': analysis['has_ssl'],
                    'has_broken_links': analysis['has_broken_links'],
                    'performance_score': analysis['performance_score'],
                    'design_quality': analysis['design_quality'],
                    'missing_features': analysis['missing_features'],
                    'findings': analysis['findings'],
                }
            )
            results.append({'business': biz.name, 'score': analysis['performance_score']})

        return {'analysed': len(results), 'results': results}

    analysis = analyse_website(url)
    return analysis


@register_runner('buying intent agent')
def run_signal_detector(agent, task):
    from discovery.models import DiscoveredBusiness, BuyingSignal

    businesses = DiscoveredBusiness.objects.filter(
        status__in=['new', 'researching']
    ).order_by('-opportunity_score')[:10]

    signals_created = 0
    for biz in businesses:
        prompt = (
            f'Analyse this business for buying signals:\n'
            f'Name: {biz.name}\nIndustry: {biz.industry}\nCountry: {biz.country}\n'
            f'Description: {biz.description}\nOpportunity Score: {biz.opportunity_score}\n'
            f'Technology Gaps: {biz.technology_gaps}\n\n'
            f'Return JSON with "signals" array. Each signal has: signal_type (one of: hiring, funding, expansion, rfp, '
            f'digital_transformation, new_product, technology_partner, tender, operational_challenge), '
            f'confidence (high/medium/low), description.'
        )
        result = call_ollama_json(prompt, 'You are a buying signal detector. Return JSON with "signals" array.')
        for sig in (result.get('signals') or [])[:3]:
            if not BuyingSignal.objects.filter(business=biz, description=sig.get('description', '')[:500]).exists():
                BuyingSignal.objects.create(
                    business=biz,
                    signal_type=sig.get('signal_type', 'other')[:30],
                    confidence=sig.get('confidence', 'medium')[:10],
                    description=sig.get('description', '')[:500],
                )
                signals_created += 1

    return {'businesses_scanned': businesses.count(), 'signals_created': signals_created}


@register_runner('email optimizer')
def run_email_crafter(agent, task):
    input_data = task.input_data or {}
    lead_id = input_data.get('lead_id')

    if lead_id:
        from leads.models import Lead
        try:
            lead = Lead.objects.get(id=lead_id)
        except Lead.DoesNotExist:
            return {'error': 'Lead not found'}

        prompt = (
            f'Write a professional outreach email for:\n'
            f'Name: {lead.first_name} {lead.last_name}\n'
            f'Company: {lead.company_name}\nIndustry: {lead.industry}\n'
            f'Country: {lead.country}\nScore: {lead.score}\n\n'
            f'From: SmoothSurf Technologies — we build digital solutions (websites, apps, AI, automation).\n'
            f'Make it personal, warm, and reference their specific industry needs.'
        )
    else:
        prompt = input_data.get('prompt', 'Write a general outreach email for a potential technology services client.')

    email_content = call_ollama(
        prompt,
        system_prompt='You are an expert sales copywriter for a tech company called SmoothSurf Technologies. Write concise, compelling outreach emails.'
    )

    to_email = input_data.get('to_email')
    if to_email and email_content:
        lines = email_content.split('\n')
        subject = lines[0].replace('Subject:', '').strip() if lines[0].lower().startswith('subject') else f'SmoothSurf Technologies — Growing Your Business'
        body = '\n'.join(lines[1:]).strip() if len(lines) > 1 else email_content
        send_result = send_email(to_email, subject, body)
        return {'email': email_content, 'sent': send_result.get('status') == 'success', 'send_result': send_result}

    return {'email': email_content, 'sent': False}


@register_runner('proposal generation agent')
def run_proposal_writer(agent, task):
    input_data = task.input_data or {}

    context = input_data.get('context', '')
    if not context and input_data.get('lead_id'):
        from leads.models import Lead
        try:
            lead = Lead.objects.get(id=input_data['lead_id'])
            context = (
                f'Client: {lead.company_name}\nIndustry: {lead.industry}\n'
                f'Country: {lead.country}\nContact: {lead.first_name} {lead.last_name}'
            )
        except Lead.DoesNotExist:
            pass

    prompt = (
        f'Generate a detailed business proposal for SmoothSurf Technologies:\n{context}\n\n'
        f'Return JSON with: title, client_background, business_problem, proposed_solution, '
        f'recommended_technology, functional_requirements (list), key_features (list), '
        f'implementation_phases (list of {{phase, description, duration}}), business_benefits (list), '
        f'estimated_timeline, estimated_value (number in USD).'
    )

    proposal_data = call_ollama_json(
        prompt,
        'You are a senior solutions architect at SmoothSurf Technologies. Generate detailed, professional proposals.'
    )

    if proposal_data and input_data.get('auto_create'):
        from outreach.models import Proposal
        Proposal.objects.create(
            title=proposal_data.get('title', 'AI-Generated Proposal')[:200],
            proposal_type=input_data.get('proposal_type', 'web_development'),
            client_background=proposal_data.get('client_background', '')[:2000],
            business_problem=proposal_data.get('business_problem', '')[:2000],
            proposed_solution=proposal_data.get('proposed_solution', '')[:3000],
            recommended_technology=proposal_data.get('recommended_technology', '')[:2000],
            key_features=str(proposal_data.get('key_features', []))[:2000],
            implementation_phases=str(proposal_data.get('implementation_phases', []))[:3000],
            business_benefits=str(proposal_data.get('business_benefits', []))[:2000],
            estimated_timeline=proposal_data.get('estimated_timeline', '8-12 weeks')[:100],
            estimated_value=proposal_data.get('estimated_value', 10000),
            generated_by_agent=True,
        )

    return proposal_data


