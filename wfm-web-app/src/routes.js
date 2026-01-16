import { BrowserRouter as Router, Route, Switch } from 'react-router-dom';
import Calculator from './components/calculator/calculator';
import Reports from './components/reports/reports';
import Projects from './components/projects/projects';

const Routes = () => {
    return (
        <Router>
            <Switch>
                <Route path="/calculator" component={Calculator} />
                <Route path="/reports" component={Reports} />
                <Route path="/projects" component={Projects} />
                <Route path="/" exact component={Calculator} /> {/* Default route */}
            </Switch>
        </Router>
    );
};

export default Routes;