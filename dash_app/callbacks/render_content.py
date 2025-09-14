from dash import Input, Output, html
import logging

def register_callback(app):
    """Register the render_content callback."""
    @app.callback(
        Output('tabs-content', 'children'),
        Input('tabs', 'value')
    )
    def render_content(tab):
        from dash_app.components.layout.global_vars import (
            get_data_load_content,
            get_data_view_content,
            get_mt5_trading_content
        )
        logging.debug(f"Rendering content for tab: {tab}")
        selected_style = getattr(app, 'selected_style', None)
        if selected_style is None:
            logging.error("No selected style found in app")
            return html.P("Error: No style selected", style={'color': '#FF5555'})
        
        if tab == 'data-load':
            return get_data_load_content(selected_style)
        elif tab == 'data-view':
            return get_data_view_content(selected_style)
        elif tab == 'mt5-trading':
            return get_mt5_trading_content(selected_style)
        return html.Div("Invalid tab selected")