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


